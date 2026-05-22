from regsentinel import datastore


def test_lookup_known_high_risk():
    res = datastore.lookup("7439-92-1")  # lead
    assert res["found"]
    assert res["name"] == "Lead"
    assert res["risk_tier"] == "high"
    assert any("Proposition 65" in r["regulation"] for r in res["regulations"])
    # every regulation carries a source
    assert all(r["source"] for r in res["regulations"])


def test_lookup_by_name_and_synonym():
    assert datastore.lookup("BPA")["cas"] == "80-05-7"
    assert datastore.lookup("bisphenol a")["cas"] == "80-05-7"


def test_lookup_unknown_does_not_fabricate():
    res = datastore.lookup("0000-00-0")
    assert res["found"] is False
    assert "regulations" not in res or not res.get("regulations")


def test_check_regulation_jurisdiction_filter():
    res = datastore.check_regulation("80-05-7", "EU")
    assert res["regulated"] is True
    assert all(r["jurisdiction"] == "EU" or "REACH" in r["regulation"] for r in res["regulations"])
    # filtering to a jurisdiction with no listing yields no matches
    none_res = datastore.check_regulation("citric acid", "EU")
    assert none_res["regulated"] is False


def test_screen_formulation_worst_case():
    res = datastore.screen_formulation([
        {"identifier": "117-81-7", "percent": 30},  # DEHP, high
        {"identifier": "water", "percent": 70},      # none
    ])
    assert res["overall_risk_tier"] == "high"
    assert res["requires_human_review"] is True
    assert len(res["flagged_components"]) == 1


def test_screen_formulation_safe_mixture():
    res = datastore.screen_formulation([
        {"identifier": "water"}, {"identifier": "sodium chloride"},
    ])
    assert res["overall_risk_tier"] in ("none", "low")
    assert res["requires_human_review"] is False
