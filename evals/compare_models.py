"""Compare two answer models on the same RAG: only the model that writes the answer changes.

    uv run python -m evals.compare_models
    uv run python -m evals.compare_models --model-b anthropic:<model id>
    uv run python -m evals.compare_models --model-b claude-code:claude-haiku-5-5   # Claude subscription, no key
    uv run python -m evals.compare_models --resume <stamp>     # continue a stopped comparison
    uv run python -m evals.compare_models --report <stamp>     # rewrite the report only

Search runs once per question and both models get the same excerpts. All answers are generated before
any is judged, so the judge does not push the local answer model out of the GPU and inflate its times.
Prices and request options per model are in evals/models.json. The API key is read from
RAG_ANTHROPIC_API_KEY and never stored.
"""

import argparse
import json
import math
import os
import re
import statistics
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import anthropic
import httpx

from evals import harness
from rag import config, grounding, ollama, pipeline, search, store
from rag.pipeline import Result
from rag.store import ScoredChunk

HERE = Path(__file__).parent
CASES = HERE / "questions.jsonl"  # never the held-out file: it is kept for the final test
MODELS = HERE / "models.json"
REPORT = HERE / "model-comparison.md"
KEY_VARIABLE = "RAG_ANTHROPIC_API_KEY"
SIDES = ("a", "b")
MAX_TOKENS = 1024
MONTHLY_QUESTIONS = 1_000_000
DISTURBED_MS = 1000  # a local call with more overhead than this shared Ollama with another program
RECOMMENDATION = """## Recommendation

<!-- Andre escreve aqui: qual modelo manter, para qual cenário, e o que mudaria a decisão -->
"""


# --- Generation: one function per provider, both streaming so the first token can be timed ---

def generate_ollama(client: httpx.Client, model: str, temperature: float, options: dict,
                    system: str, user: str) -> tuple[str, dict]:
    """Same request as rag.ollama.chat, plus streaming and the temperature of the comparison."""
    body = {"model": model, "stream": True, "shift": False,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "options": {"temperature": temperature}, **options}
    pieces, first, last = [], None, {}
    start = time.perf_counter()
    with client.stream("POST", "/api/chat", json=body) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:
                continue
            last = json.loads(line)
            if "error" in last:
                raise RuntimeError(f"Ollama: {last['error']}")
            piece = last["message"]["content"]
            if piece and first is None:
                first = time.perf_counter()
            pieces.append(piece)
    end = time.perf_counter()
    if not last.get("done"):
        raise RuntimeError("Ollama closed the stream before the answer ended")
    total = (end - start) * 1000
    worked = (last.get("prompt_eval_duration", 0) + last.get("eval_duration", 0)) / 1e6
    return "".join(pieces), {
        "ttft_ms": ((first or end) - start) * 1000, "total_ms": total,
        "overhead_ms": total - worked,  # loading the model or waiting for another program's request
        "input_tokens": last["prompt_eval_count"], "output_tokens": last["eval_count"],
        "stop_reason": last.get("done_reason"), "load_ms": last.get("load_duration", 0) / 1e6,
        "cached_input_tokens": last.get("prompt_eval_cached_count")}


def fresh_ollama(client: httpx.Client, model: str) -> None:
    """Unload and load again. Ollama keeps old prompts in memory while a model is loaded, so without this
    the second repetition of a question would skip reading the excerpts and look much faster."""
    for keep_alive in (0, "5m"):
        client.post("/api/generate", json={"model": model, "keep_alive": keep_alive}).raise_for_status()


def generate_anthropic(client: anthropic.Anthropic, model: str, options: dict,
                       system: str, user: str) -> tuple[str, dict]:
    """No temperature is sent: the API only samples at its default, 1."""
    pieces, first = [], None
    start = time.perf_counter()
    with client.messages.stream(model=model, max_tokens=MAX_TOKENS, system=system,
                                messages=[{"role": "user", "content": user}], **options) as stream:
        for piece in stream.text_stream:
            if piece and first is None:
                first = time.perf_counter()
            pieces.append(piece)
        message = stream.get_final_message()
        retries = stream.response.request.headers.get("x-stainless-retry-count", "0")
    end = time.perf_counter()
    return "".join(pieces), {
        "ttft_ms": ((first or end) - start) * 1000, "total_ms": (end - start) * 1000,
        "input_tokens": message.usage.input_tokens, "output_tokens": message.usage.output_tokens,
        "stop_reason": message.stop_reason, "retries": int(retries)}


def generate_claude_code(model: str, options: dict, extra_input_tokens: int,
                         system: str, user: str) -> tuple[str, dict]:
    """One question through `claude -p`, which uses the Claude subscription instead of an API key.

    Tools, settings, memory and MCP servers are off, but Claude Code still adds a fixed text to the prompt.
    Its size (extra_input_tokens, measured) is subtracted from the count, and the time Claude Code takes
    before it sends the request is subtracted from the times.
    """
    command = ["claude", "-p", "--model", model, "--system-prompt", system, "--tools", "", "--safe-mode",
               "--strict-mcp-config", "--no-session-persistence", "--output-format", "stream-json",
               "--include-partial-messages", "--verbose"]
    for name, value in options.items():
        command += [f"--{name}", str(value)]
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    pieces, first, last_text, done = [], None, None, None
    # An empty folder, so no project file can reach the prompt.
    with tempfile.TemporaryDirectory() as folder, subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, env=env, cwd=folder) as process:
        process.stdin.write(user)
        process.stdin.close()
        for line in process.stdout:
            now = time.perf_counter()
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            delta = message.get("event", {}).get("delta", {}) if message.get("type") == "stream_event" else {}
            if delta.get("type") == "text_delta" and delta["text"]:
                first = first or now
                pieces.append(delta["text"])
            if message.get("type") == "result":
                done, last_text = message, now
    if done is None or done["is_error"]:
        raise RuntimeError(f"Claude Code: {done['result'] if done else 'no result'}")
    if set(done["modelUsage"]) != {model} or done["num_turns"] != 1:
        raise RuntimeError(f"Claude Code did not answer with one call to {model}: {list(done['modelUsage'])}")
    usage = done["usage"]
    total = done["duration_ms"] - done["time_to_request_ms"]
    reported = sum(usage[k] for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return "".join(pieces), {
        # The clocks of the two programs differ, so the first text is placed counting back from the end.
        "ttft_ms": total - (last_text - first) * 1000 if first else total, "total_ms": total,
        "input_tokens": reported - extra_input_tokens, "output_tokens": usage["output_tokens"],
        "thinking_tokens": usage["output_tokens_details"]["thinking_tokens"],
        "reported_input_tokens": reported, "stop_reason": done["stop_reason"]}


def make_generator(spec: str, temperature: float, entry: dict) -> Callable[[str, str], tuple[str, dict]]:
    provider, _, model = spec.partition(":")
    options = entry.get("request", {})
    if provider == "ollama" and model:
        client = httpx.Client(base_url=config.OLLAMA_URL, timeout=300)
        return lambda system, user: generate_ollama(client, model, temperature, options, system, user)
    if provider in ("anthropic", "claude-code") and model and temperature != 1:
        raise SystemExit("The Anthropic API only samples at temperature 1; use --temperature 1 for both models.")
    if provider == "claude-code" and model:
        extra = entry.get("extra_input_tokens", 0)
        return lambda system, user: generate_claude_code(model, options, extra, system, user)
    if provider == "anthropic" and model:
        key = os.environ.get(KEY_VARIABLE)
        if not key:
            raise SystemExit(f"Set {KEY_VARIABLE} to use {spec}.")
        client = anthropic.Anthropic(api_key=key)
        return lambda system, user: generate_anthropic(client, model, options, system, user)
    raise SystemExit(f"Unknown model '{spec}': use ollama:<model>, anthropic:<model> or claude-code:<model>.")


# --- Pipeline steps ---

def retrieve(conn, question: str) -> list[ScoredChunk]:
    """The search of the fast mode (hybrid, no rewriting)."""
    return search.rrf(store.search_dense(conn, question), store.search_lexical(conn, question))[: config.TOP_K]


def answer_case(case: dict, chunks: list[ScoredChunk], generate) -> dict:
    """Everything up to the judge, through the project's own pipeline.finish."""
    measured: dict = {}

    def timed(system: str, user: str) -> str:
        text, numbers = generate(system, user)
        measured.update(numbers)
        return text

    result = pipeline.finish(case["question"], chunks, {}, use_judge=False, generate=timed)
    return {"id": case["id"], "type": case["type"], "result": asdict(result), "generation": measured or None,
            "citation_check": None, "grade": None}


def judge_cited(question: str, answer: str, chunks: list[ScoredChunk]) -> dict:
    """The judge again, seeing only the excerpts the answer cites, under their original numbers."""
    cited = {int(n) for n in grounding.CITATION.findall(answer)}
    excerpts = "\n\n".join(f"[{i}] {c.heading_path}\n{c.text}" for i, c in enumerate(chunks, 1) if i in cited)
    user = f"Excerpts:\n\n{excerpts}\n\nQuestion: {question}\n\nAnswer to check:\n{answer}"
    return grounding.parse_verdict(ollama.chat(
        grounding.JUDGE_PROMPT, user, model=config.JUDGE_MODEL, schema=grounding.VERDICT_SCHEMA, think=False))


def as_result(row: dict) -> Result:
    return Result(**{**row["result"], "chunks": [ScoredChunk(**c) for c in row["result"]["chunks"]]})


def judge_case(case: dict, row: dict) -> None:
    """The pipeline's judge step, the citation check (measured, never blocks) and the grade."""
    result = as_result(row)
    if not result.refused:
        text = result.answer
        start = time.perf_counter()
        result.judge = grounding.judge(result.question, text, result.chunks)
        result.timings_ms["judge"] = (time.perf_counter() - start) * 1000
        row["citation_check"] = judge_cited(result.question, text, result.chunks)
        if not result.judge["supported"]:
            result.answer, result.refused, result.refusal_reason = config.REFUSAL, True, "judge"
    row["result"] = asdict(result)
    row["grade"] = harness.grade(case, result)


# --- Metrics ---

def percentile(values: list[float], p: float) -> float:
    """Nearest rank, as in evals.harness."""
    ordered = sorted(values)
    return ordered[math.ceil(p * len(ordered)) - 1]


def cost_usd(generation: dict | None, price: dict) -> float:
    """Zero when the similarity gate refused the question: the model was not called."""
    if generation is None:
        return 0.0
    if generation["input_tokens"] > price.get("max_prompt_tokens", math.inf):
        raise ValueError("prompt longer than the price in models.json covers")
    return (generation["input_tokens"] * price["input_usd_per_mtok"]
            + generation["output_tokens"] * price["output_usd_per_mtok"]) / 1e6


def raw_correct(row: dict, cases: dict[str, dict]) -> bool:
    """Was what the model wrote right, before the citation rule and the judge? Same word check as the grade."""
    raw = row["result"]["raw_answer"] or ""
    result = as_result(row)
    result.answer, result.refused = raw, not raw or config.REFUSAL in raw
    return harness.grade(cases[row["id"]], result)["correct"]


def metrics(rows: list[dict], price: dict) -> dict:
    """Counts are [hits, total] over all the rows given (one run or the three of a model)."""
    def count(items, test):
        items = list(items)
        return [sum(bool(test(r)) for r in items), len(items)]

    def of(kind):
        return [r for r in rows if r["type"] == kind]

    calls = [r["generation"] for r in rows if r["generation"]]
    clean = [g for g in calls if g.get("overhead_ms", 0) <= DISTURBED_MS]
    checked = [r for r in rows if r["citation_check"]]
    delivered = [r for r in rows if not r["result"]["refused"]]
    result = {
        "answer_correct": count(of("answerable"), lambda r: r["grade"]["correct"]),
        "counterfactual_correct": count(of("counterfactual"), lambda r: r["grade"]["correct"]),
        "refusal_correct": count(of("refusal"), lambda r: r["grade"]["correct"]),
        "wrong_delivered": count(delivered, lambda r: not r["grade"]["correct"]),
        "citation_supports_answer": count(checked, lambda r: r["citation_check"]["supported"]),
        "citation_supports_delivered": count(delivered, lambda r: r["citation_check"]["supported"]),
        "correct_citing_listed_source": count(
            [r for r in rows if r["grade"]["correct"] and r["grade"]["cited_source"] is not None],
            lambda r: r["grade"]["cited_source"]),
        "refused_by": {reason: sum(r["result"]["refusal_reason"] == reason for r in rows)
                       for reason in ("below_threshold", "model", "citation_rule", "judge")},
        "calls": len(calls),
        "disturbed_calls": len(calls) - len(clean),
        "stop_reasons": {s: sum(g["stop_reason"] == s for g in calls) for s in sorted({g["stop_reason"] for g in calls})},
        "retried_calls": sum(g.get("retries", 0) > 0 for g in calls),
        "cost_usd": sum(cost_usd(r["generation"], price) for r in rows),
    }
    for key in ("ttft_ms", "total_ms", "input_tokens", "output_tokens"):
        values = [g[key] for g in (clean if key.endswith("_ms") else calls)]
        result[key] = {"median": statistics.median(values), "p95": percentile(values, 0.95),
                       "mean": statistics.fmean(values)}
    result["thinking_tokens_mean"] = statistics.fmean(g.get("thinking_tokens", 0) for g in calls)
    result["cost_per_question_usd"] = result["cost_usd"] / len(rows)
    result["cost_per_month_usd"] = result["cost_per_question_usd"] * MONTHLY_QUESTIONS
    return result


def unstable(runs: list[dict]) -> list[str]:
    """Questions whose grade changed between the repetitions of one model."""
    grades: dict[str, set] = {}
    for run in runs:
        for row in run["rows"]:
            grades.setdefault(row["id"], set()).add(row["grade"]["correct"])
    return [case for case, seen in grades.items() if len(seen) > 1]


def pick_divergences(runs: dict[str, list[dict]], limit: int = 5) -> list[tuple[dict, dict, int, int, int]]:
    """Questions where the models differ, by a fixed rule and not by hand.

    Largest difference in correct repetitions first, alternating between the model that did better, then
    file order. Each is shown in the first repetition where the grades differ. If fewer than `limit`
    differ in grade, the rest are questions where one answered and the other refused.
    """
    table = {side: [{r["id"]: r for r in run["rows"]} for run in runs[side]] for side in SIDES}
    better: dict[str, list] = {"a": [], "b": []}
    fill = []
    for case in table["a"][0]:
        pairs = [(a[case], b[case]) for a, b in zip(table["a"], table["b"])]
        wins_a, wins_b = (sum(p[i]["grade"]["correct"] for p in pairs) for i in (0, 1))
        differing = [n for n, (a, b) in enumerate(pairs) if a["grade"]["correct"] != b["grade"]["correct"]]
        if differing:
            n = differing[0]
            item = (*pairs[n], n + 1, wins_a, wins_b)
            better["a" if wins_a > wins_b else "b"].append((abs(wins_a - wins_b), item))
            continue
        for n, (a, b) in enumerate(pairs):
            if a["result"]["refused"] != b["result"]["refused"]:
                fill.append((a, b, n + 1, wins_a, wins_b))
                break
    queues = [[item for _, item in sorted(better[s], key=lambda pair: -pair[0])] for s in SIDES]
    picked = []
    while any(queues) and len(picked) < limit:
        for queue in queues:
            if queue and len(picked) < limit:
                picked.append(queue.pop(0))
    return picked + fill[: limit - len(picked)]


# --- Report ---

def _pct(pair: list[int]) -> str:
    hits, total = pair
    return f"{100 * hits / total:.1f}% ({hits} of {total})" if total else "—"


def _seconds(values: dict) -> str:
    return f"{values['median'] / 1000:.2f} s / {values['p95'] / 1000:.2f} s"


def _quote(text: str | None) -> str:
    return "\n".join(f"> {line}" for line in (text or "(empty)").strip().splitlines())


def _verdict(row: dict) -> str:
    result = row["result"]
    if result["judge"] is None:
        reason = {"below_threshold": "the similarity gate refused the question", "model": "the model refused",
                  "citation_rule": "the citation rule blocked the answer"}[result["refusal_reason"]]
        return f"not called ({reason})"

    def words(verdict):
        claims = "; ".join(str(c) for c in verdict["unsupported_claims"])
        return ("supported" if verdict["supported"] else "not supported") + (f" ({claims})" if claims else "")

    return f"{words(result['judge'])}; with only the cited excerpts: {words(row['citation_check'])}"


def report(runs: dict[str, list[dict]], recommendation: str = RECOMMENDATION) -> str:
    meta = {s: runs[s][0]["meta"]["comparison"] for s in SIDES}
    total = {s: metrics([r for run in runs[s] for r in run["rows"]], meta[s]["price"]) for s in SIDES}
    per_run = {s: [metrics(run["rows"], meta[s]["price"]) for run in runs[s]] for s in SIDES}
    names = {s: meta[s]["model"] for s in SIDES}
    cases = {case["id"]: case for case in harness.load_cases(CASES)}

    def written(kind):
        def value(side):
            rows = [r for run in runs[side] for r in run["rows"] if r["type"] == kind]
            return _pct([sum(raw_correct(r, cases) for r in rows), len(rows)])
        return value

    lines = ["# Model comparison", "",
             f"Same RAG, two answer models: **A** `{names['a']}` and **B** `{names['b']}`. "
             f"{len(runs['a'][0]['rows'])} questions from `evals/questions.jsonl`, {len(runs['a'])} repetitions per model, "
             f"fast mode, temperature {meta['a']['temperature']:g} for both, judge `{meta['a']['judge']}` for both.", "",
             "## Results", "", "| Metric | A | B |", "|---|---|---|"]

    def line(label, value):
        lines.append(f"| {label} | {value('a')} | {value('b')} |")

    def rounds(key):
        return lambda s: " / ".join(str(m[key][0]) for m in per_run[s])

    line("Correct answers, answerable questions", lambda s: _pct(total[s]["answer_correct"]))
    line("— correct in each repetition", rounds("answer_correct"))
    line("— correct as written by the model, before the citation rule and the judge", written("answerable"))
    line("Correct answers, invented-fact questions", lambda s: _pct(total[s]["counterfactual_correct"]))
    line("— correct in each repetition", rounds("counterfactual_correct"))
    line("— correct as written by the model, before the citation rule and the judge", written("counterfactual"))
    line("Correct refusals, questions without an answer", lambda s: _pct(total[s]["refusal_correct"]))
    line("— correct in each repetition", rounds("refusal_correct"))
    line("Questions whose grade changed between repetitions", lambda s: len(unstable(runs[s])))
    line("Wrong answers delivered", lambda s: "{} of {} delivered".format(*total[s]["wrong_delivered"]))
    line("Cited excerpts support the answer, before the judge blocks any",
         lambda s: _pct(total[s]["citation_supports_answer"]))
    line("Cited excerpts support the answer, delivered answers", lambda s: _pct(total[s]["citation_supports_delivered"]))
    line("Time to first token, median / p95", lambda s: _seconds(total[s]["ttft_ms"]))
    line("Total generation time, median / p95", lambda s: _seconds(total[s]["total_ms"]))
    line("Input tokens per question, mean / p95",
         lambda s: f"{total[s]['input_tokens']['mean']:,.0f} / {total[s]['input_tokens']['p95']:,.0f}")
    line("Output tokens per question, mean / p95",
         lambda s: f"{total[s]['output_tokens']['mean']:,.0f} / {total[s]['output_tokens']['p95']:,.0f}")
    line("— of which thinking, mean", lambda s: f"{total[s]['thinking_tokens_mean']:,.0f}")
    line("Cost of these calls at API prices", lambda s: f"${total[s]['cost_usd']:.4f}")
    line("API cost per question", lambda s: f"${total[s]['cost_per_question_usd']:.6f}")
    line("Estimated API cost, 1 million questions a month", lambda s: f"${total[s]['cost_per_month_usd']:,.2f}")

    lines += ["", "Why questions were refused, all repetitions together:", "",
              "| Refused by | A | B |", "|---|---|---|"]
    for reason, label in (("below_threshold", "Similarity gate (model not called)"), ("model", "The model"),
                          ("citation_rule", "Citation rule"), ("judge", "Judge")):
        line(label, lambda s: total[s]["refused_by"][reason])

    lines += ["", "## How to read the numbers", "",
              "- **Correct** is the harness check on required and forbidden words, not the judge's opinion.",
              "- **Correct as written** shows what the citation rule and the judge remove. The rule drops every sentence "
              "without its own citation, so a model that states the fact first and cites in the next sentence loses it.",
              f"- **Citation support** is the judge reading only the excerpts the answer cites. `{meta['a']['judge']}` "
              "has approved wrong answers before (see `CLAUDE.md`), so it is an estimate.",
              "- **Times** cover generation only, measured from this machine with the model already loaded. Search and "
              "judge are left out. All answers were generated before any was judged; in the app the judge and a local "
              "model take turns on the 4 GB GPU, so local answers are slower there (`llama3.2:3b`: median generation "
              "10.4 s in run `join-short`). Times of API models include the network.",
              "- **Tokens** are counted by each model's own tokenizer, so the same text gives different counts.",
              "- **Cost** is measured tokens times the price below, averaged over all questions, including any the "
              "similarity gate refused at no cost. It leaves out the judge, which runs locally in both cases.",
              f"- **Percentages** count every repetition. The {len(runs['a'])} repetitions ask the same questions, so they "
              "show variation and do not add new evidence about other questions.",
              "- **Differences of one or two questions** are within what small input changes already cause in this eval set."]
    for s in SIDES:
        if names[s].startswith("claude-code:"):
            effort = meta[s]["price"]["request"].get("effort", "default")
            lines += [
                f"- **{s.upper()} ran through Claude Code**, not a direct API call. Claude Code adds a fixed text of about "
                f"{meta[s]['price']['extra_input_tokens']} tokens that cannot be removed: the model reads it, and it may "
                "influence answers. It is subtracted from the tokens and costs above, so they are estimates. Times leave "
                "out Claude Code's own start. Temperature is assumed to be 1, the only value the model accepts.",
                f"- **{s.upper()} thinks before answering** (effort `{effort}`), because Claude Code cannot turn thinking "
                "off for this model. Thinking tokens are billed as output and delay the first token. The other model "
                "has no such step, so part of any quality difference may come from thinking."]
        price = meta[s]["price"]
        source = f" Source: {price['source']}, checked on {price['checked_on']}." if price.get("source") else ""
        lines.append(f"- **Price of {s.upper()}**: ${price['input_usd_per_mtok']:g} per million input tokens, "
                     f"${price['output_usd_per_mtok']:g} per million output tokens.{source} {price.get('note', '')}".rstrip())
        stops = ", ".join(f"{k}: {v}" for k, v in total[s]["stop_reasons"].items())
        lines.append(f"- **Calls to {s.upper()}**: {total[s]['calls']} (stop reasons: {stops}; left out of the "
                     f"times because the model was reloaded or kept waiting: {total[s]['disturbed_calls']}).")

    picked = pick_divergences(runs)
    lines += ["", "## Where the models differed", "",
              "Chosen by rule: largest difference in correct repetitions first, alternating between the model that did "
              "better, then file order. The answer shown is what the model wrote, before the citation rule and the judge."]
    if len(picked) < 5:
        lines += ["", f"Only {len(picked)} questions differed."]
    for a, b, number, wins_a, wins_b in picked:
        lines += ["", f"### {a['id']} ({a['type']}), repetition {number}", "", f"**Question:** {a['result']['question']}", "",
                  f"Correct repetitions: A {wins_a} of {len(runs['a'])}, B {wins_b} of {len(runs['b'])}."]
        for side, row in (("A", a), ("B", b)):
            outcome = "refused" if row["result"]["refused"] else "delivered"
            grade = "correct" if row["grade"]["correct"] else "wrong"
            lines += ["", f"**{side}** ({outcome}, graded {grade}):", "", _quote(row["result"]["raw_answer"])]
            if not row["result"]["refused"] and row["result"]["answer"] != row["result"]["raw_answer"].strip():
                lines += ["", "The citation rule cut it. The judge and the user got only:", "", _quote(row["result"]["answer"])]
            lines += ["", f"Judge: {_verdict(row)}."]
    lines += ["", "## Raw results", ""]
    lines += [f"- {s.upper()}, repetition {n}: `evals/runs/{run['file']}`" for s in SIDES for n, run in enumerate(runs[s], 1)]
    return "\n".join(lines) + "\n\n" + recommendation


def write_report(runs: dict[str, list[dict]], path: Path = REPORT) -> None:
    """Keeps the Recommendation section already in the file: it is written by hand."""
    recommendation = RECOMMENDATION
    if path.exists():
        _, heading, rest = path.read_text(encoding="utf-8").partition("## Recommendation\n")
        recommendation = heading + rest if heading else RECOMMENDATION
    path.write_text(report(runs, recommendation), encoding="utf-8")


# --- Runs on disk ---

def run_path(stamp: str, side: str, repetition: int) -> Path:
    return harness.RUNS / f"{stamp}-compare-{side}-{repetition}.json"


def load_runs(stamp: str, repetitions: int) -> dict[str, list[dict]] | None:
    """None while any run is missing or incomplete."""
    runs: dict[str, list[dict]] = {}
    for side in SIDES:
        for number in range(1, repetitions + 1):
            path = run_path(stamp, side, number)
            run = json.loads(path.read_text()) if path.exists() else {"complete": False}
            if not run["complete"]:
                return None
            runs.setdefault(side, []).append({**run, "file": path.name})
    return runs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model-a", default="ollama:llama3.2:3b")
    parser.add_argument("--model-b", default="anthropic:claude-haiku-5-5")
    parser.add_argument("--temperature", type=float, default=1.0, help="the same for both models")
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--side", choices=[*SIDES, "both"], default="both", help="run only one of the models")
    parser.add_argument("--resume", metavar="STAMP", help="continue the runs that start with this date and time")
    parser.add_argument("--report", metavar="STAMP", help="only write the report again")
    args = parser.parse_args()

    if args.report:
        runs = load_runs(args.report, args.repetitions)
        if runs is None:
            raise SystemExit("Some runs are missing or incomplete.")
        write_report(runs)
        return

    specs = {"a": args.model_a, "b": args.model_b}
    if f"ollama:{config.JUDGE_MODEL}" in specs.values():
        raise SystemExit(f"The judge ({config.JUDGE_MODEL}) cannot be one of the compared models.")
    if config.SEARCH_MODE != "hybrid" or config.REWRITE:
        raise SystemExit("The comparison uses the fast mode: unset RAG_SEARCH and RAG_REWRITE.")
    if args.resume and not re.fullmatch(r"\d{8}-\d{6}", args.resume):
        raise SystemExit("--resume takes the date and time at the start of the run files, e.g. 20261229-193000.")
    catalog = json.loads(MODELS.read_text())
    for spec in specs.values():
        if spec not in catalog:
            raise SystemExit(f"Add {spec} and its prices to {MODELS}.")
    sides = SIDES if args.side == "both" else (args.side,)
    # Before any work, so a missing key stops the command at once.
    generators = {s: make_generator(specs[s], args.temperature, catalog[specs[s]]) for s in sides}

    stamp = args.resume or f"{datetime.now():%Y%m%d-%H%M%S}"
    print(f"stamp: {stamp}", flush=True)
    cases = harness.load_cases(CASES)
    meta = harness.run_meta(argparse.Namespace(impl="handwritten", precise=False, closed_book=False))
    harness.RUNS.mkdir(exist_ok=True)

    runs: dict[tuple[str, int], dict] = {}
    for side in sides:
        for number in range(1, args.repetitions + 1):
            path = run_path(stamp, side, number)
            comparison = {"side": side, "repetition": number, "model": specs[side], "temperature": args.temperature,
                          "judge": config.JUDGE_MODEL, "price": catalog[specs[side]], "max_tokens": MAX_TOKENS
                          if specs[side].startswith("anthropic:") else None}
            if path.exists():
                run = json.loads(path.read_text())
                if run["meta"]["comparison"] != comparison:
                    raise SystemExit(f"{path.name} was made with other settings; use the same ones to resume.")
            else:
                run = {"label": f"compare-{side}-{number}", "complete": False, "summary": None, "rows": [],
                       "meta": {**meta, "config": {**meta["config"], "ANSWER_MODEL": specs[side]},
                                "comparison": comparison}}
            runs[side, number] = run

    with store.connect() as conn:
        chunks = {case["id"]: retrieve(conn, case["question"]) for case in cases}
    print("search done", flush=True)

    for side in sides:
        for number in range(1, args.repetitions + 1):
            run = runs[side, number]
            done = {row["id"] for row in run["rows"]}
            if len(done) < len(cases) and specs[side].startswith("ollama:"):
                fresh_ollama(httpx.Client(base_url=config.OLLAMA_URL, timeout=300), specs[side].partition(":")[2])
                generators[side]("Reply with OK.", "OK?")  # the first call after loading is slower; not measured
            for case in cases:
                if case["id"] in done:
                    continue
                run["rows"].append(answer_case(case, chunks[case["id"]], generators[side]))
                harness.save(run_path(stamp, side, number), run)
            print(f"generated {side}-{number}", flush=True)

    by_id = {case["id"]: case for case in cases}
    for (side, number), run in runs.items():
        for row in run["rows"]:
            if row["grade"] is None:
                judge_case(by_id[row["id"]], row)
                harness.save(run_path(stamp, side, number), run)
        run["summary"] = metrics(run["rows"], run["meta"]["comparison"]["price"])
        run["complete"] = True
        harness.save(run_path(stamp, side, number), run)
        print(f"judged {side}-{number}", flush=True)

    finished = load_runs(stamp, args.repetitions)
    if finished:
        write_report(finished)
        print(f"report: {REPORT}")
    else:
        print(f"The other model is still missing: run again with --resume {stamp}.")


if __name__ == "__main__":
    main()
