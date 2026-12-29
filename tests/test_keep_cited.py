"""Only cited sentences are delivered; an answer that also says "not found" is a refusal."""

import pytest

from rag import config, pipeline
from rag.grounding import keep_cited
from rag.store import ScoredChunk

CHUNKS = [ScoredChunk(1, "Hoth.md", "Hoth", None, "Hoth > Scientific accuracy", "x", dense_sim=0.8),
          ScoredChunk(2, "Hoth.md", "Hoth", None, "Hoth", "x", dense_sim=0.7)]


def test_uncited_sentences_are_dropped():
    assert keep_cited("Hoth is cold [2]. This matters a lot. It is like Pluto. [1]", CHUNKS) == \
        "Hoth is cold [2]. It is like Pluto. [1]"


def test_a_fully_cited_answer_is_not_changed():
    answer = "Hoth is cold [2].\nIt is like Pluto [1]."
    assert keep_cited(answer, CHUNKS) == answer


@pytest.mark.parametrize("answer", [
    "Hoth is cold.",                                       # nothing cited
    "Hoth is cold [9].",                                   # no such excerpt
    f"Hoth is cold [2]. {config.REFUSAL}",                 # the model is not sure
    "[1] Hoth > Scientific accuracy. Space.com compared it.",   # only a copied heading is cited
    "[1] Hoth > Scientific accuracy\nThe planet was studied. Space.com compared it.",
])
def test_nothing_to_deliver(answer):
    assert keep_cited(answer, CHUNKS) is None


def test_the_judge_and_the_user_get_only_the_cited_sentences(monkeypatch):
    judged = []
    monkeypatch.setattr(pipeline.grounding, "judge",
                        lambda q, a, c: judged.append(a) or {"supported": True, "unsupported_claims": []})
    raw = "Hoth is cold [2]. This matters a lot."
    result = pipeline.finish("q", CHUNKS, {}, True, generate=lambda system, user: raw)

    assert judged == ["Hoth is cold [2]."] and result.answer == "Hoth is cold [2]."
    assert result.raw_answer == raw and not result.refused
