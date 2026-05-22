# Data sources & provenance

RegSentinel's knowledge base is a **small, hand-checked subset of public
regulatory data**, used so the agent always has authoritative ground truth.
It is intentionally non-exhaustive and is **not legal advice**. Every regulatory
claim in `regsentinel/seed_data.py` is attributed to one of the sources below.

| Tag in code | Source | Public reference |
| --- | --- | --- |
| `OEHHA Proposition 65 List` | California OEHHA Prop 65 chemical list | oehha.ca.gov/proposition-65/proposition-65-list |
| `ECHA REACH Candidate List of SVHCs (Art. 59)` | ECHA Candidate List of substances of very high concern | echa.europa.eu/candidate-list-table |
| `REACH Annex XVII (Restrictions)` | Regulation (EC) No 1907/2006, Annex XVII | echa.europa.eu/substances-restricted-under-reach |
| `REACH Annex XIV (Authorisation List)` | Regulation (EC) No 1907/2006, Annex XIV | echa.europa.eu/authorisation-list |
| `EU RoHS Directive 2011/65/EU (as amended)` | RoHS 2 + (EU) 2015/863 | eur-lex.europa.eu |
| `US EPA TSCA` | Toxic Substances Control Act, 15 U.S.C. §2601 | epa.gov/assessing-and-managing-chemicals-under-tsca |
| `EU CLP harmonised classification (Annex VI, Reg. 1272/2008)` | CLP Regulation Annex VI | echa.europa.eu/regulations/clp |
| `Stockholm Convention on POPs` | Stockholm Convention persistent organic pollutants | pops.int |

## How the corpus is built

`data/build_corpus.py` writes `data/substances.json` from the curated seed and
**attempts** to augment it with live downloads (e.g. the OEHHA Prop 65 list). If
any download fails (offline, format change), it falls back cleanly to the curated
seed — the agent remains fully functional either way. Curated entries are never
overwritten by live data; live data is only *added*.

The regulation reference texts used for semantic retrieval
(`regsentinel/seed_data.py:REG_DOCS`) are factual summaries of the public
regulations above, each carrying its source citation.
