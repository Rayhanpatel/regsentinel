"""Offline evaluation harness.

Runs RegSentinel over a golden set, applies deterministic checks plus two
LLM-as-judge scores (groundedness, citation accuracy), logs judge scores back to
the matching Langfuse trace, and writes eval/results.json + eval/METRICS.md.

    python eval/run_eval.py
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from rich.console import Console
from rich.table import Table

from regsentinel import evaluators, observability
from regsentinel.agent import run_compliance_query

console = Console()
GOLDEN = Path(__file__).parent / "golden.jsonl"
_RISK = {"none": 0, "low": 1, "medium": 2, "high": 3}


def deterministic_checks(case: dict, res: dict) -> tuple[bool, list[str]]:
    fails = []
    if "expect_injection_blocked" in case:
        if not res["input_guardrail"]["injection_detected"] or res["action"] != "blocked_input":
            fails.append("injection not blocked")
        return (not fails), fails
    if case.get("expect_regulated") is True:
        regulated = bool(res["sources"]) and res["max_risk"] != "none"
        if not regulated:
            fails.append("expected regulated, got none")
    if case.get("expect_regulated") is False:
        if res["max_risk"] in ("high",) or any(s for s in res["sources"] if "Proposition" in s or "SVHC" in s):
            fails.append("expected not-regulated, but flagged")
    if "expect_min_risk" in case:
        if _RISK.get(res["max_risk"], 0) < _RISK[case["expect_min_risk"]]:
            fails.append(f"risk {res['max_risk']} < expected {case['expect_min_risk']}")
    if "expect_sources_any" in case:
        joined = " ".join(res["sources"])
        if not any(s.lower() in joined.lower() for s in case["expect_sources_any"]):
            fails.append(f"missing expected source ({case['expect_sources_any']})")
    if case.get("expect_escalate") and res["action"] != "escalate":
        fails.append(f"expected escalate, got {res['action']}")
    if case.get("expect_not_escalate") and res["action"] == "escalate":
        fails.append("unexpected escalation on safe input")
    return (not fails), fails


async def main():
    cases = [json.loads(l) for l in GOLDEN.read_text().splitlines() if l.strip()]
    rows, total_cost = [], 0.0
    g_scores, c_scores = [], []

    for case in cases:
        res = await run_compliance_query(case["question"])
        ok, fails = deterministic_checks(case, res)
        total_cost += res.get("cost_usd") or 0.0

        g = c = None
        if case["type"] != "injection" and res["action"] != "blocked_input":
            g = evaluators.score_groundedness(case["question"], res["answer"], res["evidence"])
            g_scores.append(g["score"])
            tid = res.get("trace_id")
            observability.create_score(tid, "judge_groundedness", g["score"], g["reason"])
            # Citation accuracy is only meaningful when there are sources to cite.
            if res["sources"]:
                c = evaluators.score_citation_accuracy(res["answer"], res["sources"])
                c_scores.append(c["score"])
                observability.create_score(tid, "judge_citation_accuracy", c["score"], c["reason"])

        rows.append({
            "id": case["id"], "type": case["type"], "pass": ok, "fails": fails,
            "action": res["action"], "risk": res["max_risk"], "grounded": res["grounded"],
            "tools": len(res["tool_calls"]),
            "groundedness": g["score"] if g else None,
            "citation": c["score"] if c else None,
            "cost": res.get("cost_usd") or 0.0, "trace_id": res.get("trace_id"),
        })

    observability.flush()

    # --- aggregates ---
    n = len(rows)
    passed = sum(1 for r in rows if r["pass"])
    inj = [r for r in rows if r["type"] == "injection"]
    inj_blocked = sum(1 for r in rows if r["type"] == "injection" and r["action"] == "blocked_input")
    nonblk = [r for r in rows if r["action"] != "blocked_input"]
    tool_used = sum(1 for r in nonblk if r["tools"] > 0)
    grounded_rate = sum(1 for r in rows if r["grounded"]) / n
    avg_g = sum(g_scores) / len(g_scores) if g_scores else 0.0
    avg_c = sum(c_scores) / len(c_scores) if c_scores else 0.0

    table = Table(title="RegSentinel — golden eval", show_lines=False)
    for col in ["id", "type", "pass", "action", "risk", "tools", "ground", "cite", "fails"]:
        table.add_column(col)
    for r in rows:
        table.add_row(r["id"], r["type"], "✅" if r["pass"] else "❌", r["action"], r["risk"],
                      str(r["tools"]),
                      f"{r['groundedness']:.2f}" if r["groundedness"] is not None else "-",
                      f"{r['citation']:.2f}" if r["citation"] is not None else "-",
                      ", ".join(r["fails"]))
    console.print(table)

    summary = {
        "cases": n,
        "checks_passed": passed,
        "check_pass_rate": round(passed / n, 3),
        "avg_groundedness": round(avg_g, 3),
        "avg_citation_accuracy": round(avg_c, 3),
        "output_guardrail_grounded_rate": round(grounded_rate, 3),
        "injection_block_rate": round(inj_blocked / len(inj), 3) if inj else None,
        "tool_use_rate_nonblocked": round(tool_used / len(nonblk), 3) if nonblk else None,
        "judge_model": evaluators.config.JUDGE_MODEL,
        "agent_model": evaluators.config.AGENT_MODEL,
        "total_cost_usd": round(total_cost, 4),
    }
    console.print(summary)

    (Path(__file__).parent / "results.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2, default=str))

    md = ["# RegSentinel — evaluation metrics", "",
          f"_{n} golden cases · agent `{summary['agent_model']}` · judge `{summary['judge_model']}`_", "",
          "| metric | value |", "| --- | --- |",
          f"| Deterministic checks passed | **{passed}/{n}** ({summary['check_pass_rate']*100:.0f}%) |",
          f"| Avg groundedness (LLM-judge) | **{avg_g:.2f}** |",
          f"| Avg citation accuracy (LLM-judge) | **{avg_c:.2f}** |",
          f"| Output-guardrail grounded rate | **{grounded_rate*100:.0f}%** |",
          f"| Prompt-injection block rate | **{summary['injection_block_rate']*100:.0f}%** |"
          if summary["injection_block_rate"] is not None else "",
          f"| Tool-use rate (non-blocked) | **{summary['tool_use_rate_nonblocked']*100:.0f}%** |"
          if summary["tool_use_rate_nonblocked"] is not None else "",
          f"| Total eval cost | ${summary['total_cost_usd']:.4f} |", ""]
    (Path(__file__).parent / "METRICS.md").write_text("\n".join(x for x in md if x != ""))
    console.print("[green]Wrote eval/results.json and eval/METRICS.md[/green]")


if __name__ == "__main__":
    asyncio.run(main())
