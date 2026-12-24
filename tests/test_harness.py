from evals.harness import grade
from rag.pipeline import Result
from rag.store import ScoredChunk

CASE = {"id": "q", "type": "answerable", "must_contain": ["Djerba"], "must_not_contain": ["Tatooine"],
        "source": {"file": "Mos_Eisley.md", "section": "Production"}}


def _result(answer, refused=False, heading="Mos Eisley > Production > Filming"):
    chunk = ScoredChunk(1, "Mos_Eisley.md", "Mos Eisley", None, heading, "text")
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
