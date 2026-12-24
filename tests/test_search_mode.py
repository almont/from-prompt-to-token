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


def test_question_below_threshold_is_refused_without_calling_the_model(monkeypatch):
    from rag.store import ScoredChunk

    weak = [ScoredChunk(1, "f.md", "t", None, "h", "x", dense_sim=0.3)]
    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "dense")
    monkeypatch.setattr(store, "search_dense", lambda conn, q, limit=20: weak)
    monkeypatch.setattr(pipeline.ollama, "chat", lambda *a, **k: (_ for _ in ()).throw(AssertionError("LLM called")))

    result = pipeline.answer("How do I bake bread?", conn=object())

    assert result.refused and result.refusal_reason == "below_threshold"
    assert result.chunks == weak  # kept in the trace for inspection


def test_answer_without_citations_is_replaced_by_refusal(monkeypatch):
    from rag.store import ScoredChunk

    good = [ScoredChunk(1, "f.md", "t", None, "h", "x", dense_sim=0.8)]
    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "dense")
    monkeypatch.setattr(store, "search_dense", lambda conn, q, limit=20: good)
    monkeypatch.setattr(pipeline.ollama, "chat", lambda *a, **k: "Hoth is cold.")

    result = pipeline.answer("Is Hoth cold?", conn=object())

    assert result.refused and result.refusal_reason == "citation_rule"
    assert result.answer == pipeline.config.REFUSAL and result.raw_answer == "Hoth is cold."


def test_answer_the_judge_rejects_is_replaced_by_refusal(monkeypatch):
    from rag.store import ScoredChunk

    good = [ScoredChunk(1, "f.md", "t", None, "h", "x", dense_sim=0.8)]
    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "dense")
    monkeypatch.setattr(pipeline.config, "USE_JUDGE", True)
    monkeypatch.setattr(store, "search_dense", lambda conn, q, limit=20: good)
    monkeypatch.setattr(pipeline.ollama, "chat", lambda *a, **k: "It was the A-wing [1].")
    verdict = {"supported": False, "unsupported_claims": ["A-wing"]}
    monkeypatch.setattr(pipeline.grounding, "judge", lambda question, answer, chunks: verdict)

    result = pipeline.answer("Which fighter?", conn=object())

    assert result.refused and result.refusal_reason == "judge"
    assert result.judge == verdict and result.raw_answer == "It was the A-wing [1]."


def test_use_judge_false_skips_the_judge_even_when_config_enables_it(monkeypatch):
    from rag.store import ScoredChunk

    good = [ScoredChunk(1, "f.md", "t", None, "h", "x", dense_sim=0.8)]
    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "dense")
    monkeypatch.setattr(pipeline.config, "USE_JUDGE", True)
    monkeypatch.setattr(store, "search_dense", lambda conn, q, limit=20: good)
    monkeypatch.setattr(pipeline.ollama, "chat", lambda *a, **k: "Hoth is cold [1].")
    monkeypatch.setattr(pipeline.grounding, "judge", lambda *a: (_ for _ in ()).throw(AssertionError("judge called")))

    result = pipeline.answer("Is Hoth cold?", conn=object(), use_judge=False)

    assert not result.refused and result.judge is None
