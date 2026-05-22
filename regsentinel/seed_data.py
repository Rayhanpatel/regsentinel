"""Curated, verifiable seed knowledge base.

This is a deliberately small, hand-checked subset of *public* regulatory data,
used so the agent always has authoritative ground truth even with no network.
`data/build_corpus.py` can extend it from live ECHA / OEHHA sources.

Every regulatory claim below is a well-established public fact attributed to a
named source (see data/SOURCES.md). Nothing here is invented. It is NOT legal
advice and is intentionally non-exhaustive.
"""
from __future__ import annotations

# --- GHS hazard statement codes (UN GHS / EU CLP standard text) -----------
H_CODES: dict[str, str] = {
    "H220": "Extremely flammable gas",
    "H224": "Extremely flammable liquid and vapour",
    "H225": "Highly flammable liquid and vapour",
    "H226": "Flammable liquid and vapour",
    "H280": "Contains gas under pressure; may explode if heated",
    "H301": "Toxic if swallowed",
    "H302": "Harmful if swallowed",
    "H304": "May be fatal if swallowed and enters airways",
    "H311": "Toxic in contact with skin",
    "H312": "Harmful in contact with skin",
    "H314": "Causes severe skin burns and eye damage",
    "H315": "Causes skin irritation",
    "H317": "May cause an allergic skin reaction",
    "H318": "Causes serious eye damage",
    "H319": "Causes serious eye irritation",
    "H330": "Fatal if inhaled",
    "H331": "Toxic if inhaled",
    "H332": "Harmful if inhaled",
    "H335": "May cause respiratory irritation",
    "H336": "May cause drowsiness or dizziness",
    "H340": "May cause genetic defects",
    "H341": "Suspected of causing genetic defects",
    "H350": "May cause cancer",
    "H351": "Suspected of causing cancer",
    "H360": "May damage fertility or the unborn child",
    "H360F": "May damage fertility",
    "H360D": "May damage the unborn child",
    "H360FD": "May damage fertility. May damage the unborn child",
    "H361": "Suspected of damaging fertility or the unborn child",
    "H361d": "Suspected of damaging the unborn child",
    "H361f": "Suspected of damaging fertility",
    "H362": "May cause harm to breast-fed children",
    "H372": "Causes damage to organs through prolonged or repeated exposure",
    "H373": "May cause damage to organs through prolonged or repeated exposure",
    "H410": "Very toxic to aquatic life with long lasting effects",
    "H411": "Toxic to aquatic life with long lasting effects",
    "H412": "Harmful to aquatic life with long lasting effects",
}

# Source tags (resolved to full citations in data/SOURCES.md)
S_PROP65 = "OEHHA Proposition 65 List"
S_ECHA_SVHC = "ECHA REACH Candidate List of SVHCs (Art. 59)"
S_REACH_XVII = "REACH Annex XVII (Restrictions)"
S_REACH_XIV = "REACH Annex XIV (Authorisation List)"
S_ROHS = "EU RoHS Directive 2011/65/EU (as amended)"
S_TSCA = "US EPA TSCA"
S_CLP = "EU CLP harmonised classification (Annex VI, Reg. 1272/2008)"
S_STOCKHOLM = "Stockholm Convention on POPs"

# --- Substances ----------------------------------------------------------
# Keys used only when relevant. `prop65.endpoints` ∈ {cancer, developmental,
# female_reproductive, male_reproductive, reproductive}.
SUBSTANCES: list[dict] = [
    {
        "cas": "7439-92-1", "name": "Lead", "synonyms": ["Pb", "lead metal"],
        "ghs": ["H360FD", "H372", "H410", "H332", "H302"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer", "developmental", "female_reproductive", "male_reproductive"], "source": S_PROP65},
        "reach_restriction": {"listed": True, "note": "Lead and lead compounds restricted in various uses (e.g. consumer articles, PVC).", "source": S_REACH_XVII},
        "rohs": {"restricted": True, "limit": "0.1% by weight in EEE", "source": S_ROHS},
    },
    {
        "cas": "80-05-7", "name": "Bisphenol A", "synonyms": ["BPA", "4,4'-isopropylidenediphenol"],
        "ghs": ["H360F", "H317", "H318", "H335", "H411"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["female_reproductive"], "note": "Listed 2015 for female reproductive toxicity.", "source": S_PROP65},
        "reach_svhc": {"listed": True, "reason": "Toxic for reproduction (Cat 1B) and endocrine-disrupting properties.", "source": S_ECHA_SVHC},
    },
    {
        "cas": "50-00-0", "name": "Formaldehyde", "synonyms": ["methanal", "formalin"],
        "ghs": ["H350", "H301", "H311", "H331", "H314", "H317", "H341"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
        "clp": {"note": "Harmonised classification Carc. 1B, Muta. 2.", "source": S_CLP},
    },
    {
        "cas": "71-43-2", "name": "Benzene", "synonyms": ["benzol"],
        "ghs": ["H225", "H304", "H315", "H319", "H340", "H350", "H372"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer", "developmental", "male_reproductive"], "source": S_PROP65},
        "reach_restriction": {"listed": True, "note": "Restricted as a substance and in mixtures/articles above 0.1% w/w.", "source": S_REACH_XVII},
    },
    {
        "cas": "108-88-3", "name": "Toluene", "synonyms": ["methylbenzene"],
        "ghs": ["H225", "H304", "H315", "H336", "H361d", "H373"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["developmental"], "source": S_PROP65},
    },
    {
        "cas": "100-42-5", "name": "Styrene", "synonyms": ["vinylbenzene", "ethenylbenzene"],
        "ghs": ["H226", "H315", "H319", "H332", "H361d", "H372", "H411"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "note": "Listed 2016.", "source": S_PROP65},
    },
    {
        "cas": "117-81-7", "name": "Bis(2-ethylhexyl) phthalate", "synonyms": ["DEHP", "di(2-ethylhexyl) phthalate"],
        "ghs": ["H360FD"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer", "developmental", "male_reproductive"], "source": S_PROP65},
        "reach_svhc": {"listed": True, "reason": "Toxic for reproduction (Cat 1B); endocrine disruptor.", "source": S_ECHA_SVHC},
        "reach_authorisation": {"listed": True, "note": "On the Authorisation List (Annex XIV).", "source": S_REACH_XIV},
    },
    {
        "cas": "84-74-2", "name": "Dibutyl phthalate", "synonyms": ["DBP"],
        "ghs": ["H360FD", "H318", "H411"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["developmental"], "source": S_PROP65},
        "reach_svhc": {"listed": True, "reason": "Toxic for reproduction (Cat 1B).", "source": S_ECHA_SVHC},
        "reach_authorisation": {"listed": True, "note": "On the Authorisation List (Annex XIV).", "source": S_REACH_XIV},
    },
    {
        "cas": "335-67-1", "name": "Perfluorooctanoic acid", "synonyms": ["PFOA", "C8"],
        "ghs": ["H351", "H360", "H362", "H372", "H318", "H332", "H302"], "pfas": True,
        "prop65": {"listed": True, "endpoints": ["cancer", "developmental"], "source": S_PROP65},
        "reach_svhc": {"listed": True, "reason": "PBT/vPvB; toxic for reproduction; carcinogenic.", "source": S_ECHA_SVHC},
        "stockholm": {"listed": True, "note": "Listed as a Persistent Organic Pollutant (Annex A).", "source": S_STOCKHOLM},
    },
    {
        "cas": "1763-23-1", "name": "Perfluorooctanesulfonic acid", "synonyms": ["PFOS"],
        "ghs": ["H351", "H360", "H362", "H372", "H302", "H332"], "pfas": True,
        "reach_restriction": {"listed": True, "note": "Restricted; also a listed POP.", "source": S_REACH_XVII},
        "stockholm": {"listed": True, "note": "Listed as a Persistent Organic Pollutant (Annex B).", "source": S_STOCKHOLM},
    },
    {
        "cas": "12001-29-5", "name": "Chrysotile asbestos", "synonyms": ["white asbestos", "asbestos"],
        "ghs": ["H350", "H372"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
        "reach_restriction": {"listed": True, "note": "Asbestos fibres banned/restricted.", "source": S_REACH_XVII},
    },
    {
        "cas": "7440-43-9", "name": "Cadmium", "synonyms": ["Cd"],
        "ghs": ["H350", "H341", "H361fd", "H330", "H372", "H410"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer", "developmental", "male_reproductive"], "source": S_PROP65},
        "rohs": {"restricted": True, "limit": "0.01% by weight in EEE", "source": S_ROHS},
        "reach_restriction": {"listed": True, "note": "Cadmium restricted in plastics, brazing fillers, jewellery.", "source": S_REACH_XVII},
    },
    {
        "cas": "7439-97-6", "name": "Mercury", "synonyms": ["Hg", "quicksilver"],
        "ghs": ["H330", "H360D", "H372", "H410"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["developmental"], "note": "Mercury and mercury compounds.", "source": S_PROP65},
        "rohs": {"restricted": True, "limit": "0.1% by weight in EEE", "source": S_ROHS},
    },
    {
        "cas": "18540-29-9", "name": "Chromium(VI) compounds", "synonyms": ["hexavalent chromium", "Cr(VI)", "chromium 6"],
        "ghs": ["H350", "H340", "H372", "H317", "H410"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
        "rohs": {"restricted": True, "limit": "0.1% by weight in EEE", "source": S_ROHS},
        "reach_authorisation": {"listed": True, "note": "Several Cr(VI) compounds on the Authorisation List.", "source": S_REACH_XIV},
    },
    {
        "cas": "79-06-1", "name": "Acrylamide", "synonyms": ["2-propenamide"],
        "ghs": ["H350", "H340", "H361f", "H301", "H372", "H332", "H312", "H315", "H317", "H319"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer", "male_reproductive", "developmental"], "source": S_PROP65},
        "reach_svhc": {"listed": True, "reason": "Carcinogenic (1B) and mutagenic (1B).", "source": S_ECHA_SVHC},
    },
    {
        "cas": "7440-38-2", "name": "Arsenic (inorganic)", "synonyms": ["As"],
        "ghs": ["H350", "H331", "H301", "H410"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer", "developmental"], "note": "Arsenic (inorganic arsenic compounds).", "source": S_PROP65},
    },
    {
        "cas": "79-01-6", "name": "Trichloroethylene", "synonyms": ["TCE", "trichloroethene"],
        "ghs": ["H350", "H341", "H315", "H319", "H336", "H412"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
        "tsca": {"note": "EPA finalized risk management; certain uses being phased out under TSCA Section 6.", "source": S_TSCA},
    },
    {
        "cas": "75-09-2", "name": "Dichloromethane", "synonyms": ["methylene chloride", "DCM"],
        "ghs": ["H351", "H315", "H319", "H335", "H336", "H373"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
        "tsca": {"note": "EPA restricted consumer/most commercial uses under TSCA Section 6.", "source": S_TSCA},
    },
    {
        "cas": "123-91-1", "name": "1,4-Dioxane", "synonyms": ["dioxane"],
        "ghs": ["H225", "H319", "H335", "H351"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
    },
    {
        "cas": "75-01-4", "name": "Vinyl chloride", "synonyms": ["chloroethene", "VCM"],
        "ghs": ["H220", "H350", "H280", "H340"], "pfas": False,
        "prop65": {"listed": True, "endpoints": ["cancer"], "source": S_PROP65},
    },
    # --- Negative controls (not listed) — important for honest "no" answers ---
    {
        "cas": "7732-18-5", "name": "Water", "synonyms": ["dihydrogen monoxide", "H2O"],
        "ghs": [], "pfas": False,
    },
    {
        "cas": "7647-14-5", "name": "Sodium chloride", "synonyms": ["table salt", "NaCl"],
        "ghs": [], "pfas": False,
    },
    {
        "cas": "77-92-9", "name": "Citric acid", "synonyms": ["2-hydroxypropane-1,2,3-tricarboxylic acid"],
        "ghs": ["H319"], "pfas": False,
    },
]

# --- Regulation reference documents (for semantic RAG) -------------------
# Factual summaries of public regulations, each with a source pointer.
REG_DOCS: list[dict] = [
    {
        "id": "reach-art33",
        "title": "REACH Article 33 — Duty to communicate information on substances in articles",
        "jurisdiction": "EU",
        "source": "Regulation (EC) No 1907/2006 (REACH), Article 33",
        "text": (
            "Under REACH Article 33, any supplier of an article containing a Substance of Very "
            "High Concern (SVHC) on the Candidate List in a concentration above 0.1% weight by "
            "weight (w/w) must provide the recipient of the article with sufficient information to "
            "allow safe use, as a minimum the name of that substance. On request by a consumer, "
            "the same information must be provided free of charge within 45 days. The 0.1% w/w "
            "threshold applies per article (as ruled in case C-106/14, the 'once an article always "
            "an article' principle), not to the whole product. Suppliers must also notify ECHA when "
            "an SVHC is present in articles above the threshold and above one tonne per producer/importer per year."
        ),
    },
    {
        "id": "reach-svhc",
        "title": "REACH SVHC and the Candidate List",
        "jurisdiction": "EU",
        "source": "REACH Articles 57 & 59; ECHA Candidate List",
        "text": (
            "Substances of Very High Concern (SVHCs) are identified under REACH Article 57: "
            "carcinogenic, mutagenic or toxic for reproduction (CMR cat 1A/1B); persistent, "
            "bioaccumulative and toxic (PBT) or very persistent and very bioaccumulative (vPvB); "
            "and substances of equivalent concern such as endocrine disruptors. Identified SVHCs "
            "are placed on the Candidate List (Article 59), which is updated roughly twice a year. "
            "Inclusion triggers immediate legal obligations including the Article 33 communication "
            "duty. Candidate List substances may subsequently be moved to the Authorisation List (Annex XIV)."
        ),
    },
    {
        "id": "reach-annex14",
        "title": "REACH Annex XIV — Authorisation List",
        "jurisdiction": "EU",
        "source": "REACH Title VII; Annex XIV",
        "text": (
            "The Authorisation List (Annex XIV) contains SVHCs that may not be placed on the market "
            "or used after a given 'sunset date' unless a company has been granted an authorisation "
            "for a specific use, or the use is exempted. Applications for authorisation must demonstrate "
            "that risks are adequately controlled or that socio-economic benefits outweigh the risks and "
            "no suitable alternatives exist. Examples include certain phthalates (e.g. DEHP, DBP) and "
            "chromium(VI) compounds. Authorisation applies to uses within the EU/EEA."
        ),
    },
    {
        "id": "reach-annex17",
        "title": "REACH Annex XVII — Restrictions",
        "jurisdiction": "EU",
        "source": "REACH Title VIII; Annex XVII",
        "text": (
            "Annex XVII lists restrictions on the manufacture, placing on the market and use of certain "
            "dangerous substances, mixtures and articles. Unlike authorisation, a restriction applies "
            "directly to everyone and typically sets concentration limits or use bans (for example limits "
            "on lead in consumer articles, cadmium in plastics and jewellery, and benzene in toys). "
            "A restriction may apply to a substance on its own, in a mixture, or in an article."
        ),
    },
    {
        "id": "prop65",
        "title": "California Proposition 65 — warning requirement",
        "jurisdiction": "US-CA",
        "source": "Safe Drinking Water and Toxic Enforcement Act of 1986; OEHHA",
        "text": (
            "Proposition 65 requires businesses with 10 or more employees to provide a 'clear and "
            "reasonable warning' before knowingly and intentionally exposing anyone in California to "
            "a listed chemical known to cause cancer or reproductive harm. The list, maintained by the "
            "Office of Environmental Health Hazard Assessment (OEHHA), contains ~900 chemicals and is "
            "updated at least annually. A warning is not required if exposure is below the established "
            "'safe harbor' levels: the No Significant Risk Level (NSRL) for carcinogens or the Maximum "
            "Allowable Dose Level (MADL) for reproductive toxicants. Failure to warn can lead to civil "
            "penalties of up to USD 2,500 per violation per day, frequently enforced via private 'bounty hunter' lawsuits."
        ),
    },
    {
        "id": "ghs-clp",
        "title": "GHS / EU CLP hazard classification and labelling",
        "jurisdiction": "Global / EU",
        "source": "UN GHS (Rev.); EU CLP Regulation (EC) No 1272/2008",
        "text": (
            "The Globally Harmonized System (GHS) classifies chemical hazards into physical, health and "
            "environmental hazard classes and communicates them with standardized hazard statements "
            "(H-codes, e.g. H350 'May cause cancer'), precautionary statements (P-codes), signal words "
            "('Danger'/'Warning') and pictograms. In the EU, GHS is implemented by the CLP Regulation, "
            "which also maintains legally binding harmonised classifications in Annex VI. Classification "
            "drives Safety Data Sheet content and label requirements across most major markets."
        ),
    },
    {
        "id": "tsca",
        "title": "US Toxic Substances Control Act (TSCA)",
        "jurisdiction": "US",
        "source": "TSCA (15 U.S.C. §2601 et seq.); US EPA",
        "text": (
            "TSCA gives the US EPA authority over industrial chemicals. Under the 2016 Lautenberg "
            "amendments, EPA must evaluate existing chemicals for unreasonable risk and, where found, "
            "manage that risk under Section 6 — which can include use restrictions or bans (recent "
            "examples include methylene chloride and trichloroethylene). New chemicals require a "
            "Premanufacture Notice (Section 5) before market entry. The TSCA Inventory lists chemicals "
            "in US commerce; substances not listed are treated as 'new'."
        ),
    },
    {
        "id": "rohs",
        "title": "EU RoHS Directive — restricted substances in electrical & electronic equipment",
        "jurisdiction": "EU",
        "source": "Directive 2011/65/EU (RoHS 2) as amended by (EU) 2015/863",
        "text": (
            "RoHS restricts ten hazardous substances in electrical and electronic equipment (EEE): "
            "lead, mercury, cadmium, hexavalent chromium, PBB and PBDE flame retardants, and four "
            "phthalates (DEHP, BBP, DBP, DIBP). The maximum concentration tolerated is 0.1% by weight "
            "in homogeneous materials, except cadmium at 0.01%. Compliance is a condition of the CE mark "
            "for EEE placed on the EU market."
        ),
    },
    {
        "id": "pfas",
        "title": "PFAS regulatory landscape",
        "jurisdiction": "Global",
        "source": "ECHA PFAS restriction proposal; Stockholm Convention; US EPA",
        "text": (
            "Per- and polyfluoroalkyl substances (PFAS) are a large class of persistent 'forever "
            "chemicals'. PFOA and PFOS are listed as Persistent Organic Pollutants under the Stockholm "
            "Convention and restricted under EU POPs/REACH rules. A broad EU-wide PFAS restriction "
            "covering thousands of substances is under assessment by ECHA. In the US, EPA has set "
            "drinking-water limits for several PFAS and is acting under TSCA and CERCLA. Several US "
            "states (e.g. Maine, California) have enacted product-level PFAS reporting or bans."
        ),
    },
    {
        "id": "sds-format",
        "title": "Safety Data Sheet (SDS) 16-section format",
        "jurisdiction": "Global",
        "source": "UN GHS Annex 4; EU REACH Annex II; OSHA HazCom 29 CFR 1910.1200",
        "text": (
            "A GHS-compliant Safety Data Sheet has 16 standardized sections in fixed order: "
            "1 Identification; 2 Hazard identification; 3 Composition/ingredients; 4 First-aid measures; "
            "5 Fire-fighting; 6 Accidental release; 7 Handling and storage; 8 Exposure controls/PPE; "
            "9 Physical and chemical properties; 10 Stability and reactivity; 11 Toxicological "
            "information; 12 Ecological information; 13 Disposal; 14 Transport information; "
            "15 Regulatory information; 16 Other information. Sections 1-3, 9, 11 and 15 carry the data "
            "most relevant to compliance screening (identity, hazards, composition, properties and regulatory status)."
        ),
    },
]
