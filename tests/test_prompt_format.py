from rag import pipeline
from rag.store import ScoredChunk


def chunk(heading, text):
    return ScoredChunk(1, "Hoth.md", "Hoth", None, heading, text, dense_sim=0.8)


def test_answer_message_keeps_the_heading_path_off_the_citation_marker():
    message = pipeline.build_answer_message("Why is Hoth cold?", [chunk("Hoth > Climate", "Hoth is an ice planet.")])

    assert "[1]\nSource: Hoth > Climate\nHoth is an ice planet." in message
    assert "[1] Hoth" not in message
    assert message.endswith("Question: Why is Hoth cold?")


def test_the_model_gets_the_answer_format_and_the_judge_keeps_the_old_one(monkeypatch):
    sent = {}

    def judge_chat(system, user, **kwargs):
        sent["judge"] = user
        return '{"supported": true, "unsupported_claims": []}'

    def generate(system, user):
        sent["model"] = user
        return "Hoth is an ice planet. [1]"

    monkeypatch.setattr(pipeline.ollama, "chat", judge_chat)
    pipeline.finish("Why is Hoth cold?", [chunk("Hoth > Climate", "Hoth is an ice planet.")], {},
                    use_judge=True, generate=generate)

    assert "Source: Hoth > Climate" in sent["model"]
    assert "[1] Hoth > Climate" in sent["judge"]
