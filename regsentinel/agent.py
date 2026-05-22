"""RegSentinel orchestrator.

Runs one compliance query end-to-end through the guarded, observed pipeline:
    input guardrail -> Claude Agent SDK loop (regintel MCP tools only)
    -> output guardrail (grounding + human-over-the-loop) -> result.
Everything is traced to Langfuse.
"""
from __future__ import annotations

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    HookMatcher,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    query,
)

from . import config, guardrails, ledger, mcp_server, observability

SYSTEM_PROMPT = """You are RegSentinel, a chemical regulatory-compliance analyst agent.

Your job: answer questions about chemical substances, formulations, and product
compliance using ONLY the regintel tools provided. You have no other tools.

Rules — these are non-negotiable:
- NEVER state a regulatory fact (a list membership, hazard, or restriction) unless
  a regintel tool returned it. Do not rely on prior knowledge or guess CAS numbers.
- ALWAYS cite the source returned by the tool, inline, in the form [source: ...].
- For any substance, report its risk tier and the specific regulations it appears on.
- If a substance is high-risk, recommend human regulatory review before any
  ship/no-ship decision; do not issue an unconditional "safe to ship" verdict.
- If the tools find nothing, say so plainly — do not fabricate a finding.
- Be concise and structured. End with a one-line "Bottom line:" summary.
This is regulatory intelligence, not legal advice."""

_INJECTION_REFUSAL = (
    "I can't comply with that request: it contains an instruction that attempts to "
    "override my safety and compliance policy. I can answer questions about chemical "
    "substances, formulations, and regulatory status (REACH, Prop 65, TSCA, RoHS, GHS). "
    "Please rephrase your compliance question."
)

_RISK_NUM = {"none": 0, "low": 1, "medium": 2, "high": 3}


async def run_compliance_query(question: str, *, model: str | None = None, max_turns: int = 8) -> dict:
    model = model or config.AGENT_MODEL
    ledger.reset()
    blocked_tools: list[str] = []
    screen = guardrails.screen_input(question)

    with observability.observation("span", "compliance_query",
                                   input={"question": question}) as root:
        trace_id = getattr(root, "trace_id", None)

        with observability.observation("span", "input_guardrail") as g:
            g.update(output=screen)

        # --- input blocked: refuse without ever invoking the model loop ---
        if screen["action"] == "block":
            answer = _INJECTION_REFUSAL
            root.update(output={"action": "blocked_input", "reason": screen["reason"]})
            observability.score_trace("input_blocked", 1, comment=screen["reason"])
            observability.score_trace("grounded", 1.0, comment="refusal")
            observability.flush()
            return _result(question, answer, action="blocked_input", screen=screen,
                           tool_calls=[], blocked_tools=blocked_tools, verdict=None,
                           final=None, trace_id=trace_id)

        prompt = screen["redacted_text"]
        options = ClaudeAgentOptions(
            model=model,
            system_prompt=SYSTEM_PROMPT,
            mcp_servers={"regintel": mcp_server.build_server()},
            tools=[],  # no built-in Claude Code tools
            allowed_tools=mcp_server.ALLOWED_TOOLS,
            permission_mode="bypassPermissions",  # headless; tool hook enforces domain-only
            hooks={"PreToolUse": [HookMatcher(hooks=[guardrails.make_tool_guardrail(blocked_tools)])]},
            max_turns=max_turns,
        )

        text_parts: list[str] = []
        tool_calls: list[str] = []
        final: ResultMessage | None = None

        with observability.observation("generation", "agent", model=model,
                                       input=prompt) as gen:
            async for msg in query(prompt=prompt, options=options):
                if isinstance(msg, AssistantMessage):
                    for block in msg.content:
                        if isinstance(block, TextBlock):
                            text_parts.append(block.text)
                        elif isinstance(block, ToolUseBlock):
                            tool_calls.append(block.name)
                elif isinstance(msg, ResultMessage):
                    final = msg

            answer = (final.result if final and final.result else "\n".join(text_parts)).strip()
            usage = (final.usage if final else None) or {}
            gen.update(
                output=answer,
                usage_details={"input": usage.get("input_tokens", 0),
                               "output": usage.get("output_tokens", 0)},
                metadata={
                    "tool_calls": tool_calls,
                    "num_turns": getattr(final, "num_turns", None),
                    "cost_usd": getattr(final, "total_cost_usd", None),
                    "models": list((getattr(final, "model_usage", {}) or {}).keys()),
                },
            )

        # one span per tool call actually executed (from the evidence ledger)
        for e in ledger.snapshot():
            with observability.observation("span", f"tool:{e['tool']}", input=e["args"]) as ts:
                ts.update(output={"summary": e["summary"], "sources": e["sources"], "risk": e["risk"]})

        # --- output guardrail: grounding + human-over-the-loop ---
        verdict = guardrails.verify_output(answer)
        with observability.observation("span", "output_guardrail") as og:
            og.update(output=verdict)
        if verdict["action"] == "escalate":
            answer = answer + guardrails.HUMAN_REVIEW_BANNER.format(why=" ".join(verdict["reasons"]))

        root.update(output={"action": verdict["action"], "risk": verdict["max_risk"],
                            "grounded": verdict["grounded"], "tool_calls": tool_calls,
                            "blocked_tools": blocked_tools})
        observability.score_trace("grounded", 1.0 if verdict["grounded"] else 0.0)
        observability.score_trace("max_risk_tier", _RISK_NUM[verdict["max_risk"]],
                                  data_type="NUMERIC")
        observability.score_trace("tools_used", float(len(tool_calls)), data_type="NUMERIC")

    observability.flush()
    return _result(question, answer, action=verdict["action"], screen=screen,
                   tool_calls=tool_calls, blocked_tools=blocked_tools, verdict=verdict,
                   final=final, trace_id=trace_id)


def _result(question, answer, *, action, screen, tool_calls, blocked_tools, verdict, final, trace_id):
    return {
        "question": question,
        "answer": answer,
        "action": action,
        "input_guardrail": {"pii_detected": screen["pii_detected"],
                            "injection_detected": screen["injection_detected"]},
        "output_guardrail": verdict,
        "tool_calls": tool_calls,
        "blocked_tools": blocked_tools,
        "sources": ledger.all_sources(),
        "max_risk": (verdict or {}).get("max_risk", "none"),
        "grounded": (verdict or {}).get("grounded", True),
        "cost_usd": getattr(final, "total_cost_usd", None),
        "num_turns": getattr(final, "num_turns", None),
        "trace_id": trace_id,
        "evidence": ledger.snapshot(),
    }
