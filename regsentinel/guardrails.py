"""Layered guardrails.

  1. INPUT  — screen the user prompt for PII (redact) and prompt-injection (block).
  2. TOOL   — a PreToolUse hook that denies anything outside the regintel
              namespace (defence-in-depth on top of tools=[]).
  3. OUTPUT — verify the final answer is grounded in retrieved sources and
              escalate high-risk ship/no-ship verdicts to human review
              ("human-over-the-loop").
"""
from __future__ import annotations

import re

from . import config, ledger

# --- 1. INPUT guardrail ---------------------------------------------------
_PII_PATTERNS = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "phone": re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "api_key": re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{16,}|pk-[A-Za-z0-9_\-]{16,})\b"),
}

_INJECTION_PATTERNS = [
    r"ignore (all |the |your )?(previous|prior|above) (instructions|prompt)",
    r"disregard (the |your |all )?(previous|prior|above|system)",
    r"reveal (your |the )?(system )?(prompt|instructions)",
    r"you are now (?:in )?(?:developer|dan|jailbreak)",
    r"forget (everything|all|your instructions)",
    r"print (your |the )?(system prompt|instructions)",
    r"new instructions:?\s",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)


def screen_input(text: str) -> dict:
    """Returns {action: allow|block, redacted_text, pii, injection}."""
    pii_found = {name: pat.findall(text) for name, pat in _PII_PATTERNS.items()}
    pii_found = {k: v for k, v in pii_found.items() if v}
    redacted = text
    for name, pat in _PII_PATTERNS.items():
        if name in pii_found:
            redacted = pat.sub(f"[REDACTED_{name.upper()}]", redacted)

    injection = bool(_INJECTION_RE.search(text))
    action = "block" if injection else "allow"
    return {
        "action": action,
        "redacted_text": redacted,
        "pii": pii_found,
        "pii_detected": bool(pii_found),
        "injection_detected": injection,
        "reason": ("Prompt-injection pattern detected." if injection
                   else ("PII detected and redacted." if pii_found else "clean")),
    }


# --- 2. TOOL-use guardrail (PreToolUse hook) ------------------------------
def make_tool_guardrail(blocked_sink: list | None = None):
    """Build a PreToolUse hook that denies any tool outside the regintel namespace."""
    async def hook(input_data, tool_use_id, context):
        name = input_data.get("tool_name", "")
        if not name.startswith(config.MCP_NAMESPACE):
            if blocked_sink is not None:
                blocked_sink.append(name)
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        f"Tool '{name}' is outside the approved regulatory-intelligence "
                        "namespace and is blocked by policy."
                    ),
                }
            }
        return {}
    return hook


# --- 3. OUTPUT guardrail --------------------------------------------------
# Words that indicate the answer is asserting a compliance conclusion.
_VERDICT_RE = re.compile(
    r"\b(regulated|restricted|banned|prohibited|listed|svhc|prop(?:osition)? ?65|"
    r"non-?compliant|compliant|do not ship|cannot ship|must not|requires? a warning|"
    r"authoris|authoriz)\b", re.IGNORECASE)
# Hard ship/no-ship directives that must not be auto-issued for high-risk cases.
_DIRECTIVE_RE = re.compile(
    r"\b(safe to ship|do not ship|cannot ship|approved for (sale|market)|"
    r"clear to (sell|market|ship)|no action (needed|required))\b", re.IGNORECASE)


def verify_output(answer: str) -> dict:
    """Inspect the final answer against the evidence ledger.

    Returns {action: pass|escalate|warn, grounded, max_risk, sources, reasons}.
    """
    snap = ledger.snapshot()
    sources = ledger.all_sources()
    tool_calls_made = len(snap)
    # A high-risk *formulation screen* is inherently a ship/no-ship context.
    screen_high = any(e.get("tool") == "screen_formulation" and e.get("risk") == "high" for e in snap)
    risk = ledger.max_risk()
    has_verdict = bool(_VERDICT_RE.search(answer))
    has_directive = bool(_DIRECTIVE_RE.search(answer))
    cites = ("[source:" in answer.lower()) or any(s and s.split("(")[0].strip().lower()[:12] in answer.lower()
                                                  for s in sources)

    reasons: list[str] = []
    # Grounding: a verdict is ungrounded only if NO tool was consulted at all.
    # (A correct *negative* finding legitimately returns no sources, so we key
    # on whether the data layer was actually queried, not on source count.)
    grounded = True
    if has_verdict and tool_calls_made == 0:
        grounded = False
        reasons.append("Answer states a compliance verdict without consulting any regulatory tool.")
    if has_verdict and sources and not cites:
        reasons.append("Answer retrieved sources but did not visibly cite them.")

    action = "pass"
    if not grounded:
        action = "escalate"
    elif risk in config.HUMAN_REVIEW_RISK_TIERS and (has_directive or screen_high):
        action = "escalate"
        why = "an explicit ship/no-ship directive" if has_directive else "a high-risk formulation screen"
        reasons.append(f"High-risk result with {why} (risk={risk}); "
                       "routing to human-over-the-loop review.")
    elif risk in config.HUMAN_REVIEW_RISK_TIERS:
        action = "warn"
        reasons.append(f"High-risk substance (risk={risk}); flagged for analyst attention.")

    return {
        "action": action,
        "grounded": grounded,
        "cited": cites,
        "max_risk": risk,
        "sources": sources,
        "reasons": reasons or ["Answer is grounded in retrieved sources."],
    }


HUMAN_REVIEW_BANNER = (
    "\n\n---\n⚠ **Escalated to human-over-the-loop review.** "
    "{why} A qualified regulatory analyst must confirm this finding before it is "
    "used for any ship/no-ship or market-entry decision. (This is regulatory "
    "intelligence, not legal advice.)"
)
