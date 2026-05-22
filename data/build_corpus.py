"""Build data/substances.json from the curated seed, optionally augmented with
live public data (best-effort).

    python data/build_corpus.py            # seed + attempt live downloads
    python data/build_corpus.py --offline  # seed only

Live downloads are best-effort: any failure falls back to the curated seed.
Curated entries are never overwritten — live data is only *added*.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from regsentinel import seed_data  # noqa: E402

OUT = REPO / "data" / "substances.json"

# Public OEHHA Proposition 65 list (CSV). URL/format can change over time, so this
# is wrapped in best-effort error handling.
OEHHA_CSV_URLS = [
    "https://oehha.ca.gov/media/downloads/crnr/p65chemicalslistsinglefile.csv",
    "https://oehha.ca.gov/media/downloads/proposition-65/p65single.csv",
]


def _norm_cas(cas: str) -> str:
    return cas.strip()


def fetch_oehha(existing_cas: set[str]) -> list[dict]:
    """Try to fetch the OEHHA Prop 65 list and return *new* substances only."""
    # Use certifi's CA bundle if available (uv-managed Python often lacks system certs).
    try:
        import ssl
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = None
    for url in OEHHA_CSV_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "RegSentinel/0.1"})
            with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:  # noqa: S310
                raw = resp.read().decode("utf-8", errors="replace")
            rows = list(csv.DictReader(io.StringIO(raw)))
            added = []
            for row in rows:
                cas = _norm_cas(row.get("CAS No.") or row.get("CAS Number") or row.get("CAS") or "")
                name = (row.get("Chemical") or row.get("Title") or "").strip()
                tox = (row.get("Type of Toxicity") or row.get("Toxicity") or "").lower()
                if not cas or cas.lower() in ("", "none", "---") or cas in existing_cas:
                    continue
                endpoints = []
                if "cancer" in tox:
                    endpoints.append("cancer")
                if "developmental" in tox:
                    endpoints.append("developmental")
                if "female" in tox:
                    endpoints.append("female_reproductive")
                if "male" in tox:
                    endpoints.append("male_reproductive")
                added.append({
                    "cas": cas, "name": name, "synonyms": [], "ghs": [], "pfas": False,
                    "prop65": {"listed": True, "endpoints": endpoints or ["reproductive"],
                               "source": seed_data.S_PROP65},
                })
                existing_cas.add(cas)
            print(f"  OEHHA: fetched {len(rows)} rows, added {len(added)} new substances from {url}")
            return added
        except Exception as e:  # noqa: BLE001
            print(f"  OEHHA: {url} failed ({type(e).__name__}: {e}); trying next / falling back")
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="seed only, no downloads")
    args = ap.parse_args()

    substances = [dict(s) for s in seed_data.SUBSTANCES]
    existing = {s["cas"] for s in substances}
    print(f"Curated seed: {len(substances)} substances.")

    if not args.offline:
        substances += fetch_oehha(existing)

    OUT.write_text(json.dumps(substances, indent=2))
    print(f"Wrote {len(substances)} substances -> {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
