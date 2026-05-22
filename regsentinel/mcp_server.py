"""The "Regulatory Intelligence" MCP server — RegSentinel's agentic-ready data.

Mirrors 3E's pattern of exposing trusted regulatory data to an agent over MCP.
Four in-process tools wrap the deterministic data store and the RAG index. Every
tool returns human-readable text *with explicit [source: ...] citations* plus
machine-readable structured_content, and records its sources in the ledger.
"""
from __future__ import annotations

import json
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from . import datastore, ledger, rag


def _ok(text: str, structured: dict) -> dict:
    return {"content": [{"type": "text", "text": text}], "structured_content": structured}


@tool(
    "lookup_substance",
    "Look up a chemical substance by CAS number, name, or synonym. Returns GHS "
    "hazards, regulatory list memberships, and an overall risk tier, each with its source.",
    {"identifier": str},
)
async def lookup_substance(args: dict[str, Any]) -> dict[str, Any]:
    res = datastore.lookup(args["identifier"])
    if not res["found"]:
        ledger.record("lookup_substance", args, [], res["message"])
        return _ok(res["message"], res)

    lines = [f"Substance: {res['name']} (CAS {res['cas']}) — risk tier: {res['risk_tier'].upper()}"]
    if res["ghs_hazards"]:
        lines.append("GHS hazards: " + "; ".join(f"{h['code']} {h['statement']}" for h in res["ghs_hazards"]))
    if res["pfas"]:
        lines.append("Classified as a PFAS ('forever chemical').")
    if res["regulations"]:
        lines.append("Regulatory status:")
        for r in res["regulations"]:
            lines.append(f"  - {r['regulation']} ({r['jurisdiction']}): {r['detail']} [source: {r['source']}]")
    else:
        lines.append("No regulatory list memberships found in the curated knowledge base.")
    sources = [r["source"] for r in res["regulations"]]
    body = "\n".join(lines)
    ledger.record("lookup_substance", args, sources, lines[0], risk=res["risk_tier"], text=body)
    return _ok(body, res)


@tool(
    "check_regulation",
    "Check whether a substance is regulated, optionally filtered by jurisdiction "
    "or regulation (e.g. 'EU', 'US-CA', 'REACH', 'Prop 65', 'RoHS').",
    {"identifier": str, "jurisdiction": str},
)
async def check_regulation(args: dict[str, Any]) -> dict[str, Any]:
    res = datastore.check_regulation(args["identifier"], args.get("jurisdiction") or None)
    if not res.get("found"):
        ledger.record("check_regulation", args, [], res.get("message", ""))
        return _ok(res.get("message", "Not found."), res)
    verdict = "REGULATED" if res["regulated"] else "no matching regulation found"
    lines = [f"{res['name']} (CAS {res['cas']}) — filter: {res['jurisdiction_filter']} -> {verdict}."]
    for r in res["regulations"]:
        lines.append(f"  - {r['regulation']} ({r['jurisdiction']}): {r['detail']} [source: {r['source']}]")
    sources = [r["source"] for r in res["regulations"]]
    body = "\n".join(lines)
    ledger.record("check_regulation", args, sources, lines[0], risk=res.get("risk_tier", "none"), text=body)
    return _ok(body, res)


_SCREEN_SCHEMA = {
    "type": "object",
    "properties": {
        "components": {
            "type": "array",
            "description": "Formulation components",
            "items": {
                "type": "object",
                "properties": {
                    "identifier": {"type": "string", "description": "CAS number or name"},
                    "percent": {"type": "number", "description": "weight percent (optional)"},
                },
                "required": ["identifier"],
            },
        }
    },
    "required": ["components"],
}


@tool(
    "screen_formulation",
    "Screen a multi-component product/formulation against all known regulations. "
    "Returns per-component findings and the worst-case risk tier for the mixture.",
    _SCREEN_SCHEMA,
)
async def screen_formulation(args: dict[str, Any]) -> dict[str, Any]:
    components = args.get("components", [])
    if isinstance(components, str):  # tolerate a JSON-encoded string
        components = json.loads(components)
    res = datastore.screen_formulation(components)
    lines = [f"Screened {res['component_count']} component(s) — overall risk tier: "
             f"{res['overall_risk_tier'].upper()}."]
    if res["requires_human_review"]:
        lines.append("⚠ HIGH-RISK: this result requires human regulatory review before any ship/no-ship decision.")
    for c in res["components"]:
        tag = c["risk_tier"].upper()
        regs = ", ".join(c["regulations"]) if c["regulations"] else "no listed regulations"
        lines.append(f"  - {c['input']} ({c.get('name') or 'unknown'}): {tag} — {regs}")
    src = []
    for c in components:
        ident = c.get("identifier") or c.get("cas") or c.get("name", "")
        sub = datastore.lookup(ident)
        src += [r["source"] for r in sub.get("regulations", [])]
    body = "\n".join(lines)
    ledger.record("screen_formulation", {"n": res["component_count"]}, src, lines[0],
                  risk=res["overall_risk_tier"], text=body)
    return _ok(body, res)


@tool(
    "search_regulatory_text",
    "Search authoritative regulation reference texts (REACH, Prop 65, TSCA, RoHS, "
    "GHS/CLP, PFAS, SDS format) for narrative/explanatory questions. Returns passages with sources.",
    {"query": str},
)
async def search_regulatory_text(args: dict[str, Any]) -> dict[str, Any]:
    hits = rag.search(args["query"], k=3)
    if not hits:
        ledger.record("search_regulatory_text", args, [], "no passages")
        return _ok("No relevant regulatory passages found.", {"hits": []})
    lines = []
    for h in hits:
        lines.append(f"### {h['title']} (relevance {h['relevance']})\n{h['text']}\n[source: {h['source']}]")
    body = "\n\n".join(lines)
    ledger.record("search_regulatory_text", args, [h["source"] for h in hits], f"{len(hits)} passages", text=body)
    return _ok(body, {"hits": hits})


REGINTEL_TOOLS = [lookup_substance, check_regulation, screen_formulation, search_regulatory_text]

# Fully-qualified names the agent is allowed to call (server name = "regintel").
TOOL_NAMES = ["lookup_substance", "check_regulation", "screen_formulation", "search_regulatory_text"]
ALLOWED_TOOLS = [f"mcp__regintel__{n}" for n in TOOL_NAMES]


def build_server():
    return create_sdk_mcp_server(name="regintel", version="1.0.0", tools=REGINTEL_TOOLS)
