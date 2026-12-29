"""Search also runs on a rewritten question; the user's own question still decides everything else."""

import pytest

from rag import pipeline, store
from rag.store import ScoredChunk


@pytest.fixture
def flow(monkeypatch):
    """Dense search finds chunk 1 for the user's question and chunk 2 for the rewritten one."""
    prompts, sims = [], {"original": 0.8, "rewritten": 0.9}

    def dense(conn, q, limit=20):
        id, kind = (2, "rewritten") if q == "rewritten" else (1, "original")
        return [ScoredChunk(id, f"{id}.md", "t", None, "h", f"text {id}", dense_sim=sims[kind])]

    monkeypatch.setattr(pipeline.config, "SEARCH_MODE", "hybrid")
    monkeypatch.setattr(pipeline.config, "REWRITE", True)
    monkeypatch.setattr(pipeline.rewrite, "rewrite_question", lambda q: "rewritten")
    monkeypatch.setattr(store, "search_dense", dense)
    monkeypatch.setattr(store, "search_lexical", lambda conn, q, limit=20: [])
    monkeypatch.setattr(pipeline.ollama, "chat",
                        lambda system, user, **k: prompts.append(user) or pipeline.config.REFUSAL)
    return prompts, sims


def test_results_of_both_questions_are_fused_and_the_model_answers_the_original(flow):
    prompts, _ = flow
    result = pipeline.answer("original", conn=object())

    assert [c.id for c in result.chunks] == [1, 2]
    assert result.rewritten == "rewritten"
    assert prompts[0].endswith("Question: original")


def test_similarity_of_the_rewritten_question_does_not_open_the_threshold(flow):
    prompts, sims = flow
    sims["original"] = 0.3
    result = pipeline.answer("original", conn=object())

    assert result.refusal_reason == "below_threshold" and not prompts


def test_rewriting_can_be_turned_off(flow, monkeypatch):
    monkeypatch.setattr(pipeline.config, "REWRITE", False)
    result = pipeline.answer("original", conn=object())

    assert [c.id for c in result.chunks] == [1] and result.rewritten is None


def test_rewriting_keeps_its_own_model_when_the_answer_model_changes(monkeypatch):
    from rag import config, rewrite

    used = []
    monkeypatch.setattr(rewrite.ollama, "chat", lambda system, user, model: used.append(model) or " new ")

    assert rewrite.rewrite_question("q") == "new" and used == [config.REWRITE_MODEL]


def test_precise_mode_rewrites_and_answers_with_the_larger_model(flow, monkeypatch):
    models = []
    monkeypatch.setattr(pipeline.config, "REWRITE", False)
    monkeypatch.setattr(pipeline.ollama, "chat",
                        lambda system, user, model=None: models.append(model) or pipeline.config.REFUSAL)

    precise = pipeline.answer("original", conn=object(), precise=True)
    fast = pipeline.answer("original", conn=object())

    assert precise.rewritten == "rewritten" and fast.rewritten is None
    assert models == [pipeline.config.PRECISE_MODEL, None]
