from rag import pipeline, store


def test_dense_mode_searches_by_embedding(monkeypatch):
    calls = []
    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "dense")
    monkeypatch.setattr(store, "search_dense", lambda conn, q, limit=20: calls.append(("dense", q)) or [])
    monkeypatch.setattr(store, "search_lexical", lambda conn, q, limit=20: calls.append(("lexical", q)) or [])

    result = pipeline.answer("Where is Hoth?", conn=object())

    assert calls == [("dense", "Where is Hoth?")]
    assert result.refused and result.refusal_reason == "no_results"


def test_hybrid_mode_runs_both_searches(monkeypatch):
    calls = []
    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "hybrid")
    monkeypatch.setattr(store, "search_dense", lambda conn, q, limit=20: calls.append("dense") or [])
    monkeypatch.setattr(store, "search_lexical", lambda conn, q, limit=20: calls.append("lexical") or [])

    pipeline.answer("Where is Hoth?", conn=object())

    assert sorted(calls) == ["dense", "lexical"]
