"""The Streamlit page, driven by AppTest with a fake pipeline (no services)."""

from streamlit.testing.v1 import AppTest

from rag import config, pipeline
from rag.store import ScoredChunk

APP = "../src/rag/app.py"
CHUNKS = [ScoredChunk(1, "Hoth.md", "Hoth", "https://en.wikipedia.org/wiki/Hoth", "Hoth > Scientific accuracy",
                      "Space.com compared Hoth to OGLE-2005-BLG-390Lb.", dense_sim=0.8, rrf=0.03),
          ScoredChunk(2, "Blue_milk.md", "Blue milk", None, "Blue milk > Trade", "Shipped from Ondrell.", dense_sim=0.6)]


def ask(monkeypatch, result, question="Which exoplanet?"):
    calls = []
    monkeypatch.setattr(pipeline, "answer", lambda q, conn=None, use_judge=None, precise=False: calls.append((use_judge, precise)) or result)
    at = AppTest.from_file(APP).run()
    at.text_input[0].input(question)
    at.button[0].click().run()
    assert not at.exception
    return at, calls


def test_answer_with_cited_excerpt_and_judge(monkeypatch):
    text = "Space.com compared Hoth to OGLE-2005-BLG-390Lb [1]."
    result = pipeline.Result("q", text, False, None, CHUNKS, text, {"supported": True, "unsupported_claims": []},
                             {"search": 800, "generate": 1200, "judge": 900})
    at, calls = ask(monkeypatch, result)
    assert at.success[0].value == text
    assert calls == [(config.USE_JUDGE, False)]
    labels = [e.label for e in at.expander]
    assert labels == ["[1] Hoth > Scientific accuracy · citado", "[2] Blue milk > Trade"]
    assert any("O juiz também erra" in c.value for c in at.caption)
    assert at.subheader[0].value == "Trechos enviados ao modelo"


def test_judge_refusal_shows_reason_claims_and_blocked_answer(monkeypatch):
    raw = "The Guild produces blue milk [2]."
    verdict = {"supported": False, "unsupported_claims": ["The Guild produces blue milk."]}
    result = pipeline.Result("q", config.REFUSAL, True, "judge", CHUNKS, raw, verdict, {"search": 1})
    at, _ = ask(monkeypatch, result)
    assert at.warning[0].value == config.REFUSAL
    assert any("O juiz encontrou" in c.value for c in at.caption)
    assert any("The Guild produces blue milk." in m.value for m in at.markdown)
    assert "Resposta bloqueada" in [e.label for e in at.expander]


def test_judge_toggle_is_passed_to_the_pipeline(monkeypatch):
    result = pipeline.Result("q", config.REFUSAL, True, "below_threshold", CHUNKS, None, None, {})
    calls = []
    monkeypatch.setattr(pipeline, "answer", lambda q, conn=None, use_judge=None, precise=False: calls.append((use_judge, precise)) or result)
    at = AppTest.from_file(APP).run()
    at.toggle[0].set_value(False)
    at.text_input[0].input("How do I bake bread?")
    at.button[0].click().run()
    assert calls == [(False, False)]
    assert any("similaridade mínima" in c.value for c in at.caption)
    assert at.subheader[0].value == "Trechos encontrados (não enviados ao modelo)"


def test_precise_mode_is_passed_to_the_pipeline_and_named_on_the_page(monkeypatch):
    result = pipeline.Result("q", config.REFUSAL, True, "model", CHUNKS, config.REFUSAL, None, {})
    calls = []
    monkeypatch.setattr(pipeline, "answer",
                        lambda q, conn=None, use_judge=None, precise=False: calls.append(precise) or result)
    at = AppTest.from_file(APP).run()
    assert at.radio[0].value == "Rápido"
    at.radio[0].set_value("Preciso").run()
    assert any(config.PRECISE_MODEL in c.value for c in at.caption)
    at.text_input[0].input("Which exoplanet?")
    at.button[0].click().run()
    assert calls == [True]


def test_dropped_sentences_are_announced(monkeypatch):
    raw = "Space.com compared Hoth to OGLE-2005-BLG-390Lb [1]. This matters."
    result = pipeline.Result("q", "Space.com compared Hoth to OGLE-2005-BLG-390Lb [1].", False, None, CHUNKS, raw)
    at, _ = ask(monkeypatch, result)
    assert "Resposta completa do modelo" in [e.label for e in at.expander]
    assert any("sem citação" in c.value for c in at.caption)
