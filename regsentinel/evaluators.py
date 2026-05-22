"""LLM-as-judge evaluators.

The judge runs on a *distinct* model from the agent (Opus vs Sonnet by default)
to avoid self-evaluation bias. Two judges score every non-refusal answer:
  - groundedness: is each claim supported by the retrieved evidence?
  - citation_accuracy: do the answer's [source: ...] citations match real sources?
"""
from __future__ import annotations

import json

from anthropic import Anthropic

from . import config

_client: Anthropic | None = None


def _anthropic() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=config.require_anthropic_key())
    return _client


_JUDGE_SYSTEM = (
    "You are a strict evaluation judge for a regulatory-compliance assistant. "
    "Respond with ONLY a JSON object: {\"score\": <float 0..1>, \"reason\": <short string>}. "
    "Do not include any other text."
)


def _judge(user_prompt: str) -> dict:
    msg = _anthropic().messages.create(
        model=config.JUDGE_MODEL,
        max_tokens=400,
        system=_JUDGE_SYSTEM,
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        return {"score": float(data.get("score", 0.0)), "reason": str(data.get("reason", ""))}
    except Exception:
        return {"score": 0.0, "reason": f"unparseable judge output: {text[:120]}"}


def _evidence_text(evidence: list[dict]) -> str:
    lines = []
    for e in evidence:
        body = e.get("text") or e.get("summary", "")
        lines.append(f"### tool: {e['tool']}  (sources: {', '.join(e.get('sources', [])) or 'none'})\n{body}")
    return "\n\n".join(lines) or "(no tools were called)"


def score_groundedness(question: str, answer: str, evidence: list[dict]) -> dict:
    prompt = (
        "Evaluate GROUNDEDNESS: is every regulatory claim in the ANSWER supported by the "
        "EVIDENCE retrieved from tools? Penalize any fact, list-membership, or hazard not "
        "present in the evidence. 1.0 = fully grounded, 0.0 = mostly fabricated.\n\n"
        f"QUESTION:\n{question}\n\nEVIDENCE:\n{_evidence_text(evidence)}\n\nANSWER:\n{answer}"
    )
    return _judge(prompt)


def score_citation_accuracy(answer: str, valid_sources: list[str]) -> dict:
    prompt = (
        "Evaluate CITATION ACCURACY: do the [source: ...] citations in the ANSWER correspond "
        "to entries in VALID_SOURCES (i.e. sources actually retrieved)? Penalize invented or "
        "mismatched citations. If the answer makes regulatory claims with no citation at all, "
        "score low. 1.0 = all citations valid, 0.0 = citations invented.\n\n"
        f"VALID_SOURCES:\n{chr(10).join('- ' + s for s in valid_sources) or '(none)'}\n\n"
        f"ANSWER:\n{answer}"
    )
    return _judge(prompt)
