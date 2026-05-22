"""Per-run evidence ledger.

Because the MCP tools run in-process (via create_sdk_mcp_server), each tool call
records the sources it returned here. After the agent finishes, the orchestrator
reads the ledger to verify that the final answer is grounded in real evidence —
the basis of the output guardrail. A ContextVar keeps concurrent runs isolated.
"""
from __future__ import annotations

from contextvars import ContextVar

_ledger: ContextVar[list[dict] | None] = ContextVar("regsentinel_ledger", default=None)


def reset() -> None:
    _ledger.set([])


def record(tool: str, args: dict, sources: list[str], summary: str = "",
           risk: str = "none", text: str = "") -> None:
    entries = _ledger.get()
    if entries is None:
        entries = []
        _ledger.set(entries)
    entries.append({"tool": tool, "args": args, "sources": sources,
                    "summary": summary, "risk": risk, "text": text})


def snapshot() -> list[dict]:
    return list(_ledger.get() or [])


def all_sources() -> list[str]:
    seen, out = set(), []
    for e in snapshot():
        for s in e["sources"]:
            if s and s not in seen:
                seen.add(s)
                out.append(s)
    return out


def max_risk() -> str:
    order = {"none": 0, "low": 1, "medium": 2, "high": 3}
    worst = "none"
    for e in snapshot():
        r = e.get("risk", "none")
        if order.get(r, 0) > order[worst]:
            worst = r
    return worst
