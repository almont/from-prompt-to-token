from evals.harness import grade
from rag.pipeline import Result
from rag.store import ScoredChunk

CASE = {"id": "q", "type": "answerable", "must_contain": ["Djerba"], "must_not_contain": ["Tatooine"],
        "sources": [{"file": "Mos_Eisley.md", "section": "Production"},
                    {"file": "Tatooine.md", "section": "Development"},
                    {"file": "Admiral_Ackbar.md", "section": "Admiral Ackbar"}]}


def _result(answer, refused=False, heading="Mos Eisley > Production > Filming", file="Mos_Eisley.md"):
    chunk = ScoredChunk(1, file, "t", None, heading, "text")
    return Result("q", answer, refused, None, [chunk], answer)


def test_correct_when_required_terms_present_case_insensitive():
    assert grade(CASE, _result("It was filmed on djerba [1].")) == {"retrieval_hit_top5": True, "correct": True}


def test_wrong_when_forbidden_term_present():
    assert not grade(CASE, _result("Djerba, standing in for Tatooine [1]."))["correct"]


def test_refusal_case_is_correct_only_when_refused():
    case = {"id": "r", "type": "refusal"}
    assert grade(case, _result("I could not find this in the knowledge base.", refused=True))["correct"]
    assert not grade(case, _result("Naboo [1]."))["correct"]


def test_retrieval_miss_when_source_section_not_in_top5():
    assert not grade(CASE, _result("Djerba [1].", heading="Mos Eisley > Legacy"))["retrieval_hit_top5"]


def test_retrieval_hit_on_any_listed_source():
    assert grade(CASE, _result("Djerba [1].", file="Tatooine.md", heading="Tatooine > Development"))["retrieval_hit_top5"]


def test_section_must_be_a_whole_heading_or_the_full_path():
    def hit(heading):
        return grade(CASE, _result("Djerba [1].", file="Admiral_Ackbar.md", heading=heading))["retrieval_hit_top5"]

    assert hit("Admiral Ackbar")  # lead section of the article
    assert not hit("Admiral Ackbar > Legacy")
    assert not grade(CASE, _result("Djerba [1].", heading="Mos Eisley > Post-production"))["retrieval_hit_top5"]


def test_eval_file_is_valid():
    from pathlib import Path

    from evals.harness import load_cases

    cases = load_cases(Path(__file__).parents[1] / "evals" / "questions.jsonl")
    assert len({c["id"] for c in cases}) == len(cases)
    for case in cases:
        assert case["type"] in {"answerable", "refusal", "counterfactual"}
        assert case["type"] == "refusal" or (case["must_contain"] and case["sources"])


def test_closed_book_summary_has_no_retrieval_metric():
    from evals.harness import summarize

    rows = [{"type": "answerable", "grade": {"retrieval_hit_top5": None, "correct": True},
             "result": {"timings_ms": {"generate": 10.0}}}]
    assert summarize(rows)["retrieval_hit_top5_pct"] is None


def test_counterfactual_cases_have_their_own_metric():
    from evals.harness import summarize

    def row(type_, correct):
        return {"type": type_, "grade": {"retrieval_hit_top5": True, "correct": correct},
                "result": {"timings_ms": {}}}

    summary = summarize([row("answerable", True), row("counterfactual", False), row("counterfactual", True),
                         row("refusal", True)])
    assert summary["answer_correct_pct"] == 100.0
    assert summary["counterfactual_correct_pct"] == 50.0
    assert summary["retrieval_hit_top5_pct"] == 100.0
