from regsentinel import rag


def test_build_index_and_search():
    n = rag.build_index()
    assert n >= 10
    hits = rag.search("What must I communicate under REACH Article 33?", k=3)
    assert hits, "expected at least one passage"
    top = hits[0]
    assert top["source"], "every passage must carry a source"
    # the most relevant passage for an Article 33 query should be the Art. 33 doc
    assert any("33" in h["title"] or "Article 33" in h["source"] for h in hits)


def test_search_returns_relevance_ordered():
    hits = rag.search("RoHS limits for lead in electronics", k=3)
    assert hits
    relevances = [h["relevance"] for h in hits]
    assert relevances == sorted(relevances, reverse=True)
