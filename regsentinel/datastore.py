"""Deterministic regulatory data store.

Exact lookups over curated substance data. Compliance list-membership is a
*precision* problem, so this layer is rule-based and fully traceable — never
fuzzy/semantic. Each returned fact carries the source it came from.
"""
from __future__ import annotations

import json
from functools import lru_cache

from . import config, seed_data

# Regulation fields on a substance record -> human-readable regulation name.
_REG_FIELDS = {
    "prop65": "California Proposition 65",
    "reach_svhc": "REACH SVHC (Candidate List)",
    "reach_restriction": "REACH Annex XVII (Restriction)",
    "reach_authorisation": "REACH Annex XIV (Authorisation)",
    "rohs": "EU RoHS",
    "tsca": "US TSCA",
    "clp": "EU CLP harmonised classification",
    "stockholm": "Stockholm Convention (POP)",
}

_REG_JURISDICTION = {
    "prop65": "US-CA", "reach_svhc": "EU", "reach_restriction": "EU",
    "reach_authorisation": "EU", "rohs": "EU", "tsca": "US",
    "clp": "EU", "stockholm": "Global",
}

# Hazard codes that denote a *known* CMR / persistent hazard -> high risk.
_HIGH_RISK_HCODES = {"H350", "H340", "H360", "H360F", "H360D", "H360FD"}
_MED_RISK_HCODES = {"H351", "H341", "H361", "H361d", "H361f"}


@lru_cache(maxsize=1)
def _raw_substances() -> list[dict]:
    """Load from data/substances.json if present (built corpus), else seed."""
    if config.SUBSTANCES_PATH.exists():
        try:
            return json.loads(config.SUBSTANCES_PATH.read_text())
        except Exception:
            pass
    return seed_data.SUBSTANCES


@lru_cache(maxsize=1)
def _index() -> dict[str, dict]:
    """Map normalized CAS and names/synonyms -> substance record."""
    idx: dict[str, dict] = {}
    for rec in _raw_substances():
        idx[_norm(rec["cas"])] = rec
        for key in [rec["name"], *rec.get("synonyms", [])]:
            idx.setdefault(_norm(key), rec)
    return idx


def _norm(s: str) -> str:
    return " ".join(str(s).strip().lower().split())


def expand_ghs(codes: list[str]) -> list[dict]:
    return [{"code": c, "statement": seed_data.H_CODES.get(c, "Unknown hazard code")} for c in codes]


def _regulations_for(rec: dict) -> list[dict]:
    """Normalize a substance record's regulatory fields into a uniform list."""
    out: list[dict] = []
    for field, regname in _REG_FIELDS.items():
        val = rec.get(field)
        if not val:
            continue
        detail_parts = []
        for k in ("endpoints", "reason", "note", "limit"):
            if val.get(k):
                v = val[k]
                detail_parts.append(", ".join(v) if isinstance(v, list) else str(v))
        out.append({
            "regulation": regname,
            "jurisdiction": _REG_JURISDICTION[field],
            "status": "listed/restricted",
            "detail": "; ".join(detail_parts) or "listed",
            "source": val.get("source", "see SOURCES.md"),
        })
    return out


def _risk_tier(rec: dict, regulations: list[dict]) -> str:
    codes = set(rec.get("ghs", []))
    if codes & _HIGH_RISK_HCODES:
        return "high"
    if rec.get("pfas") or any("Authorisation" in r["regulation"] or "Restriction" in r["regulation"]
                              or "Stockholm" in r["regulation"] for r in regulations):
        return "high"
    # Prop 65 cancer/repro listing is a known hazard -> high
    p65 = rec.get("prop65")
    if p65 and ({"cancer", "reproductive", "developmental", "female_reproductive", "male_reproductive"}
                & set(p65.get("endpoints", []))):
        return "high"
    if codes & _MED_RISK_HCODES or rec.get("rohs") or rec.get("reach_svhc"):
        return "medium"
    if regulations or codes:
        return "low"
    return "none"


def lookup(identifier: str) -> dict:
    """Look up a substance by CAS number, name, or synonym."""
    rec = _index().get(_norm(identifier))
    if rec is None:
        return {"found": False, "query": identifier,
                "message": f"No record for '{identifier}' in the curated knowledge base."}
    regulations = _regulations_for(rec)
    return {
        "found": True,
        "cas": rec["cas"],
        "name": rec["name"],
        "synonyms": rec.get("synonyms", []),
        "pfas": bool(rec.get("pfas")),
        "ghs_hazards": expand_ghs(rec.get("ghs", [])),
        "regulations": regulations,
        "risk_tier": _risk_tier(rec, regulations),
    }


def check_regulation(identifier: str, jurisdiction: str | None = None) -> dict:
    """Check a substance against regulations, optionally filtered by jurisdiction
    (e.g. 'EU', 'US', 'US-CA', 'Global') or regulation keyword (e.g. 'prop 65', 'reach')."""
    base = lookup(identifier)
    if not base["found"]:
        return base
    regs = base["regulations"]
    if jurisdiction:
        jl = jurisdiction.lower().replace(" ", "")
        def match(r):
            return (jl in r["jurisdiction"].lower().replace(" ", "")
                    or jl in r["regulation"].lower().replace(" ", ""))
        regs = [r for r in regs if match(r)]
    return {
        "found": True, "cas": base["cas"], "name": base["name"],
        "jurisdiction_filter": jurisdiction or "all",
        "regulated": bool(regs),
        "regulations": regs,
        "risk_tier": base["risk_tier"],
    }


def screen_formulation(components: list[dict]) -> dict:
    """Screen a multi-component formulation.

    components: list of {"identifier": <cas|name>, "percent": <optional float>}.
    Returns per-component findings and the worst-case risk tier for the mixture.
    """
    order = {"none": 0, "low": 1, "medium": 2, "high": 3}
    results, worst = [], "none"
    for comp in components:
        ident = comp.get("identifier") or comp.get("cas") or comp.get("name", "")
        res = lookup(ident)
        tier = res.get("risk_tier", "none") if res.get("found") else "unknown"
        if tier in order and order[tier] > order[worst]:
            worst = tier
        results.append({
            "input": ident,
            "percent": comp.get("percent"),
            "found": res.get("found", False),
            "name": res.get("name"),
            "risk_tier": tier,
            "regulations": [r["regulation"] for r in res.get("regulations", [])],
        })
    flagged = [r for r in results if r["risk_tier"] in ("medium", "high")]
    return {
        "component_count": len(components),
        "overall_risk_tier": worst,
        "flagged_components": flagged,
        "components": results,
        "requires_human_review": worst in config.HUMAN_REVIEW_RISK_TIERS,
    }


def all_cas() -> list[str]:
    return [r["cas"] for r in _raw_substances()]
