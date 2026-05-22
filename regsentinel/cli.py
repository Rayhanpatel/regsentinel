"""Command-line interface: `python -m regsentinel "<question>"`."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from rich.console import Console
from rich.panel import Panel

from . import config, rag
from .agent import run_compliance_query

console = Console()


def _print_human(res: dict) -> None:
    console.print(Panel(res["answer"], title="RegSentinel", border_style="cyan"))
    risk = res.get("max_risk", "none")
    color = {"high": "red", "medium": "yellow", "low": "green", "none": "dim"}.get(risk, "white")
    ig = res["input_guardrail"]
    lines = [
        f"[bold]action[/bold]: {res['action']}",
        f"[bold]risk[/bold]: [{color}]{risk}[/{color}]   "
        f"[bold]grounded[/bold]: {res['grounded']}",
        f"[bold]tools[/bold]: {', '.join(res['tool_calls']) or 'none'}",
        f"[bold]blocked tools[/bold]: {', '.join(res['blocked_tools']) or 'none'}",
        f"[bold]input guardrail[/bold]: pii={ig['pii_detected']} injection={ig['injection_detected']}",
        f"[bold]sources[/bold]: {'; '.join(res['sources']) or 'none'}",
        f"[bold]cost[/bold]: ${(res.get('cost_usd') or 0):.5f}   turns: {res.get('num_turns')}",
    ]
    if res.get("trace_id"):
        lines.append(f"[bold]langfuse trace[/bold]: {res['trace_id']}")
    console.print(Panel("\n".join(lines), title="trace summary", border_style="magenta"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="regsentinel",
                                     description="Chemical regulatory compliance agent.")
    parser.add_argument("question", nargs="*", help="compliance question to ask")
    parser.add_argument("--model", default=None, help=f"agent model (default {config.AGENT_MODEL})")
    parser.add_argument("--json", action="store_true", help="emit raw JSON result")
    parser.add_argument("--build-index", action="store_true", help="(re)build the RAG index and exit")
    args = parser.parse_args(argv)

    if args.build_index:
        n = rag.build_index(force=True)
        console.print(f"Indexed {n} regulation documents into ChromaDB.")
        return 0

    question = " ".join(args.question).strip()
    if not question:
        parser.error("provide a question, e.g. regsentinel \"Is BPA restricted in the EU?\"")

    res = asyncio.run(run_compliance_query(question, model=args.model))
    if args.json:
        print(json.dumps(res, indent=2, default=str))
    else:
        _print_human(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
