"""Model comparison: same excerpts and rules for both models, measured and reported without judgement calls."""

import json

import anthropic
import httpx
import httpx2
import pytest

from evals import compare_models as cm
from rag import config, ollama
from rag.store import ScoredChunk

CHUNKS = [ScoredChunk(1, "Hoth.md", "Hoth", None, "Hoth", "Hoth is icy.", dense_sim=0.9),
          ScoredChunk(2, "Hoth.md", "Hoth", None, "Hoth > Other", "Unrelated.", dense_sim=0.8)]
CASE = {"id": "q1", "question": "What is Hoth like?", "type": "answerable", "must_contain": ["icy"],
        "sources": [{"file": "Hoth.md", "section": "Hoth"}]}
NUMBERS = {"ttft_ms": 100.0, "total_ms": 200.0, "input_tokens": 1000, "output_tokens": 100, "stop_reason": "stop"}
PRICE = {"input_usd_per_mtok": 0.10, "output_usd_per_mtok": 0.50, "max_prompt_tokens": 100_000}


def _row(answer="Hoth is icy [1].", case=CASE):
    return cm.answer_case(case, CHUNKS, lambda system, user: (answer, dict(NUMBERS)))


@pytest.fixture
def judge(monkeypatch):
    """A fake judge that records what it reads and approves unless told otherwise."""
    seen, verdicts = [], []

    def chat(system, user, **kwargs):
        seen.append(user)
        return json.dumps({"supported": verdicts.pop(0) if verdicts else True, "unsupported_claims": []})

    monkeypatch.setattr(ollama, "chat", chat)
    return seen, verdicts


def test_citation_check_shows_only_the_cited_excerpt_with_its_own_number(judge):
    seen, _ = judge
    row = _row("Something unrelated [2].")
    cm.judge_case(CASE, row)
    assert "[1] Hoth\n" in seen[0] and "[2] Hoth > Other" in seen[0]
    assert "Hoth is icy" not in seen[1] and "[2] Hoth > Other" in seen[1]


def test_judge_blocks_the_answer_but_the_citation_check_does_not(judge):
    _, verdicts = judge
    verdicts += [False, True, True, False]
    blocked, delivered = _row(), _row()
    cm.judge_case(CASE, blocked)
    cm.judge_case(CASE, delivered)
    assert blocked["result"]["refusal_reason"] == "judge" and not blocked["grade"]["correct"]
    assert delivered["grade"]["correct"] and not delivered["citation_check"]["supported"]


def test_question_stopped_by_the_gate_never_calls_the_model_and_costs_nothing():
    far = [ScoredChunk(1, "Hoth.md", "Hoth", None, "Hoth", "Hoth is icy.", dense_sim=0.1)]
    row = cm.answer_case(CASE, far, lambda *_: pytest.fail("model called"))
    assert row["generation"] is None and cm.cost_usd(None, PRICE) == 0


def test_cost_is_tokens_times_price_projected_over_all_questions(judge):
    called, gated = _row(), {**_row(), "generation": None}
    for row in (called, gated):
        cm.judge_case(CASE, row)
    result = cm.metrics([called, gated], PRICE)
    assert result["cost_usd"] == pytest.approx(0.00015)
    assert result["cost_per_month_usd"] == pytest.approx(75)
    with pytest.raises(ValueError):
        cm.cost_usd({**NUMBERS, "input_tokens": 100_001}, PRICE)


def test_percentile_uses_nearest_rank():
    assert cm.percentile(list(range(1, 101)), 0.95) == 95
    assert cm.percentile([7], 0.95) == 7


def test_calls_disturbed_by_another_program_count_for_answers_but_not_for_times(judge):
    rows = [_row(), _row()]
    rows[1]["generation"].update(ttft_ms=20_000.0, overhead_ms=15_000.0)
    for row in rows:
        cm.judge_case(CASE, row)
    result = cm.metrics(rows, PRICE)
    assert result["ttft_ms"]["p95"] == 100 and result["disturbed_calls"] == 1
    assert result["answer_correct"] == [2, 2] and result["cost_usd"] == pytest.approx(0.0003)


def test_ollama_stream_gives_text_tokens_and_the_requested_temperature():
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        lines = [{"message": {"content": "Icy"}, "done": False},
                 {"message": {"content": " [1]."}, "done": False},
                 {"message": {"content": ""}, "done": True, "done_reason": "stop", "prompt_eval_count": 9, "eval_count": 3}]
        return httpx.Response(200, text="\n".join(json.dumps(x) for x in lines))

    client = httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler))
    text, numbers = cm.generate_ollama(client, "m", 1.0, {}, "s", "u")
    assert text == "Icy [1]." and (numbers["input_tokens"], numbers["output_tokens"]) == (9, 3)
    assert 0 < numbers["ttft_ms"] <= numbers["total_ms"]
    assert sent[0]["options"] == {"temperature": 1.0} and sent[0]["shift"] is False


def test_anthropic_stream_gives_text_tokens_and_sends_no_temperature():
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        events = [
            {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "x", "content": [],
             "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 9, "output_tokens": 1}}},
            {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
            {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Icy [1]."}},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 5}},
            {"type": "message_stop"}]
        body = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        return httpx2.Response(200, text=body, headers={"content-type": "text/event-stream"})

    client = anthropic.Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    text, numbers = cm.generate_anthropic(client, "x", {"thinking": {"type": "disabled"}}, "s", "u")
    assert text == "Icy [1]."
    assert (numbers["input_tokens"], numbers["output_tokens"], numbers["stop_reason"], numbers["retries"]) == (9, 5, "end_turn", 0)
    assert "temperature" not in sent[0] and sent[0]["thinking"] == {"type": "disabled"}


def test_anthropic_needs_temperature_one_and_the_key_variable(monkeypatch):
    monkeypatch.delenv(cm.KEY_VARIABLE, raising=False)
    with pytest.raises(SystemExit, match="temperature 1"):
        cm.make_generator("anthropic:x", 0, {})
    with pytest.raises(SystemExit, match=cm.KEY_VARIABLE):
        cm.make_generator("anthropic:x", 1, {})


FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys, time
assert "ANTHROPIC_API_KEY" not in os.environ and sys.stdin.read() == "u" and not os.listdir(".")
print(json.dumps({"type": "stream_event", "event": {"delta": {"type": "thinking_delta", "thinking": "hm"}}}), flush=True)
print(json.dumps({"type": "stream_event", "event": {"delta": {"type": "text_delta", "text": "Icy [1]."}}}), flush=True)
time.sleep(0.05)
print(json.dumps({"type": "result", "is_error": ERROR, "result": "limit reached", "num_turns": 1, "modelUsage": {"m": {}},
    "duration_ms": 1500, "time_to_request_ms": 500, "stop_reason": "end_turn", "usage": {"input_tokens": 2,
    "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0, "output_tokens": 30,
    "output_tokens_details": {"thinking_tokens": 20}}}), flush=True)
"""


@pytest.mark.parametrize("error", [False, True])
def test_claude_code_uses_the_subscription_and_removes_its_own_text_and_start(monkeypatch, tmp_path, error):
    program = tmp_path / "claude"
    program.write_text(FAKE_CLAUDE.replace("ERROR", str(error)))
    program.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path), prepend=":")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "must not be used")
    generate = cm.make_generator("claude-code:m", 1, {"extra_input_tokens": 900, "request": {"effort": "low"}})
    if error:  # e.g. the subscription limit: stop, so --resume can continue later
        with pytest.raises(RuntimeError, match="limit reached"):
            generate("s", "u")
        return
    text, numbers = generate("s", "u")
    assert text == "Icy [1]."
    assert (numbers["input_tokens"], numbers["output_tokens"], numbers["thinking_tokens"]) == (102, 30, 20)
    assert numbers["total_ms"] == 1000 and 700 < numbers["ttft_ms"] < 960


def _runs(judge, answers_a, answers_b):
    """One run per model, one question per answer."""
    runs = {}
    for side, answers in (("a", answers_a), ("b", answers_b)):
        rows = []
        for n, answer in enumerate(answers, 1):
            case = {**CASE, "id": f"q{n}"}
            row = _row(answer, case)
            cm.judge_case(case, row)
            rows.append(row)
        meta = {"comparison": {"model": f"model-{side}", "temperature": 1.0, "judge": "judge", "price": PRICE}}
        runs[side] = [{"rows": rows, "meta": meta, "file": f"{side}.json"}]
    return runs


def test_divergences_alternate_between_the_model_that_did_better(judge):
    good, bad = "Hoth is icy [1].", config.REFUSAL
    runs = _runs(judge, [good, good, good, bad, good], [bad, bad, good, good, good])
    assert [a["id"] for a, *_ in cm.pick_divergences(runs)] == ["q1", "q4", "q2"]


def test_raw_answer_counts_a_fact_that_the_citation_rule_removed(judge):
    row = _row("Hoth is icy. It is far away [1].")
    cm.judge_case(CASE, row)
    assert row["result"]["answer"] == "It is far away [1]." and not row["grade"]["correct"]
    assert cm.raw_correct(row, {"q1": CASE})
    assert not cm.raw_correct(_row(config.REFUSAL), {"q1": CASE})


def test_report_shows_what_was_left_when_the_citation_rule_cuts_an_answer(judge):
    runs = _runs(judge, ["Hoth is icy. It is far away [1]."], ["Hoth is icy [1]."])
    runs["a"][0]["rows"][0]["id"] = runs["b"][0]["rows"][0]["id"] = "q01"  # a real id: the report reads the cases
    text = cm.report(runs)
    assert "The judge and the user got only:\n\n> It is far away [1]." in text and text.count("got only") == 1


def test_report_keeps_a_recommendation_written_by_hand(judge, tmp_path, monkeypatch):
    runs = _runs(judge, ["Hoth is icy [1]."], [config.REFUSAL])
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps(CASE))
    monkeypatch.setattr(cm, "CASES", cases)
    path = tmp_path / "report.md"
    cm.write_report(runs, path)
    first = path.read_text()
    assert first.endswith(cm.RECOMMENDATION) and "| Correct answers, answerable questions | 100.0% (1 of 1) | 0.0% (0 of 1) |" in first
    path.write_text(first + "\nKeep A.\n")
    cm.write_report(runs, path)
    assert path.read_text().endswith("Keep A.\n")
