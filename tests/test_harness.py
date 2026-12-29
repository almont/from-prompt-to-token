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
    assert grade(CASE, _result("It was filmed on djerba [1].")) == {
        "retrieval_hit_top5": True, "correct": True, "cited_source": True}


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


def test_a_joined_chunk_counts_as_each_of_its_sections():
    def hit(sections):
        result = _result("Djerba [1].", heading="Mos Eisley")
        result.chunks[0].sections = sections
        return grade(CASE, result)

    joined = hit(["Mos Eisley", "Mos Eisley > Production"])
    assert joined["retrieval_hit_top5"] and joined["cited_source"]
    assert not hit(["Mos Eisley", "Mos Eisley > Legacy"])["retrieval_hit_top5"]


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
             "result": {"refused": False, "timings_ms": {"generate": 10.0}}}]
    assert summarize(rows)["retrieval_hit_top5_pct"] is None


def test_counterfactual_cases_have_their_own_metric():
    from evals.harness import summarize

    def row(type_, correct):
        return {"type": type_, "grade": {"retrieval_hit_top5": True, "correct": correct},
                "result": {"refused": False, "timings_ms": {}}}

    summary = summarize([row("answerable", True), row("counterfactual", False), row("counterfactual", True),
                         row("refusal", True)])
    assert summary["answer_correct_pct"] == 100.0
    assert summary["counterfactual_correct_pct"] == 50.0
    assert summary["retrieval_hit_top5_pct"] == 100.0


def test_cited_source_looks_at_the_cited_excerpt_not_at_the_top5():
    chunks = [ScoredChunk(1, "Mos_Eisley.md", "t", None, "Mos Eisley > Production", "x"),
              ScoredChunk(2, "Hoth.md", "t", None, "Hoth", "x")]

    def cited(answer, refused=False):
        return grade(CASE, Result("q", answer, refused, None, chunks, answer))["cited_source"]

    assert cited("Djerba [1].") is True
    assert cited("Djerba [2].") is False
    assert cited("Djerba [9].") is False
    assert cited("I could not find this in the knowledge base.", refused=True) is None


def test_refusal_cases_have_no_cited_source():
    assert grade({"id": "r", "type": "refusal"}, _result("Naboo [1]."))["cited_source"] is None


def _row(type_="answerable", correct=True, refused=False, cited=None, generate=1.0):
    return {"id": "x", "type": type_, "grade": {"retrieval_hit_top5": True, "correct": correct, "cited_source": cited},
            "result": {"answer": "a", "refused": refused, "timings_ms": {"generate": generate}}}


def test_wrong_delivered_counts_wrong_answers_but_not_refusals():
    from evals.harness import summarize

    summary = summarize([_row(), _row(correct=False), _row(correct=False, refused=True),
                         _row("refusal", correct=False), _row("refusal", refused=True)])
    assert summary["wrong_delivered"] == 2


def test_cited_source_is_measured_among_correct_answers():
    from evals.harness import summarize

    summary = summarize([_row(cited=True), _row(cited=False), _row(correct=False, cited=False)])
    assert summary["correct_citing_source_pct"] == 50.0


def test_summary_has_median_and_p90():
    from evals.harness import summarize

    summary = summarize([_row(generate=float(n)) for n in range(1, 11)])
    assert summary["generate_ms_median"] == 6 and summary["generate_ms_p90"] == 9
    assert summarize([_row(generate=7.0)])["generate_ms_p90"] == 7


def _run(monkeypatch, tmp_path, answer, *extra):
    import contextlib
    import json

    from evals import harness

    cases = tmp_path / "cases.jsonl"
    cases.write_text("".join(json.dumps({**CASE, "id": i, "question": i}) + "\n" for i in ("a", "b")))
    monkeypatch.setattr(harness, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(harness.store, "connect", lambda: contextlib.nullcontext())
    monkeypatch.setattr(harness.pipeline, "answer", answer)
    monkeypatch.setattr("sys.argv", ["harness", "--label", "t", "--cases", str(cases), *extra])
    try:
        harness.main()
    finally:
        saved = [json.loads(p.read_text()) for p in (tmp_path / "runs").glob("*.json")]
    return saved


def test_the_run_records_its_configuration(monkeypatch, tmp_path):
    [run] = _run(monkeypatch, tmp_path, lambda q, conn, **kw: _result("Djerba [1]."), "--precise")
    assert run["complete"] is True and len(run["rows"]) == 2
    meta = run["meta"]
    assert meta["precise"] is True and meta["impl"] == "handwritten" and meta["closed_book"] is False
    assert len(meta["git_commit"]) == 40 and isinstance(meta["git_dirty"], bool)
    assert meta["config"]["PRECISE_MODEL"] and meta["config"]["TOP_K"]
    assert "DATABASE_URL" not in meta["config"]  # may hold a password


def test_a_crash_keeps_the_finished_cases(monkeypatch, tmp_path):
    import json

    import pytest

    def answer(question, conn, **kw):
        if question == "b":
            raise RuntimeError("Ollama is down")
        return _result("Djerba [1].")

    with pytest.raises(RuntimeError):
        _run(monkeypatch, tmp_path, answer)
    [path] = (tmp_path / "runs").glob("*.json")
    run = json.loads(path.read_text())
    assert run["complete"] is False and [r["id"] for r in run["rows"]] == ["a"]
