"""Evaluation harness: run the eval set through the pipeline and write a report (concepts: evals, harness).

    uv run python -m evals.harness --label skeleton
    uv run python -m evals.harness --label next --compare evals/runs/<previous>.json
    uv run python -m evals.harness --label llamaindex --impl llamaindex
"""

import argparse
import json
import math
import statistics
import subprocess
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from rag import config, pipeline, store
from rag.grounding import CITATION

RUNS = Path(__file__).parent / "runs"


def load_cases(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _is_source(chunk, source: dict) -> bool:
    """The section is the full heading path (article lead) or one whole heading below the title.

    A chunk made of joined sections counts as any of them.
    """
    return chunk.file == source["file"] and any(
        source["section"] == path or source["section"] in path.split(" > ")[1:]
        for path in chunk.sections or [chunk.heading_path])


def _cites_source(result: pipeline.Result, sources: list[dict]) -> bool:
    cited = {int(n) for n in CITATION.findall(result.answer)}
    return any(_is_source(c, s) for i, c in enumerate(result.chunks, 1) if i in cited for s in sources)


def grade(case: dict, result: pipeline.Result, closed_book: bool = False) -> dict:
    text = result.answer.lower()
    sources = case.get("sources", [])
    in_top5 = None if closed_book else any(
        _is_source(c, s) for c in result.chunks[:5] for s in sources)
    if case["type"] == "refusal":
        correct = result.refused
    else:
        correct = (not result.refused
                   and all(term.lower() in text for term in case.get("must_contain", []))
                   and not any(term.lower() in text for term in case.get("must_not_contain", [])))
    # Kept apart from "correct": the list of sources may miss a section that also states the fact.
    graded = case["type"] != "refusal" and not result.refused and not closed_book
    return {"retrieval_hit_top5": in_top5, "correct": correct,
            "cited_source": _cites_source(result, sources) if graded else None}


def summarize(rows: list[dict]) -> dict:
    answerable = [r for r in rows if r["type"] == "answerable"]
    counterfactual = [r for r in rows if r["type"] == "counterfactual"]
    refusals = [r for r in rows if r["type"] == "refusal"]
    def pct(items, key):
        values = [r["grade"][key] for r in items if r["grade"].get(key) is not None]
        return round(100 * sum(values) / len(values), 1) if values else None

    summary = {
        "cases": len(rows),
        "retrieval_hit_top5_pct": pct(answerable + counterfactual, "retrieval_hit_top5"),
        "answer_correct_pct": pct(answerable, "correct"),
        "counterfactual_correct_pct": pct(counterfactual, "correct"),
        "refusal_correct_pct": pct(refusals, "correct"),
        "correct_citing_source_pct": pct([r for r in rows if r["grade"]["correct"]], "cited_source"),
        "wrong_delivered": sum(not r["grade"]["correct"] and not r["result"]["refused"] for r in rows),
    }
    for step in sorted({k for r in rows for k in r["result"]["timings_ms"]}):
        values = sorted(r["result"]["timings_ms"][step] for r in rows if step in r["result"]["timings_ms"])
        summary[f"{step}_ms_median"] = round(statistics.median(values))
        summary[f"{step}_ms_p90"] = round(values[math.ceil(0.9 * len(values)) - 1])
    return summary


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=Path(__file__).parent, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def run_meta(args: argparse.Namespace) -> dict:
    """What produced the run: code version, flags and settings (without service URLs, which may hold passwords)."""
    status = _git("status", "--porcelain", "--untracked-files=no")
    return {"started_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}", "git_commit": _git("rev-parse", "HEAD"),
            "git_dirty": None if status is None else bool(status),
            "impl": args.impl, "precise": args.precise, "closed_book": args.closed_book,
            "config": {k: v for k, v in vars(config).items() if k.isupper() and not k.endswith("_URL")}}


def save(path: Path, run: dict) -> None:
    """Write to a temporary file first, so a crash never leaves half a JSON."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(run, indent=2))
    temporary.replace(path)


def report(label: str, summary: dict, rows: list[dict], previous: dict | None) -> str:
    lines = [f"# Eval run: {label}", "", "| Metric | This run | Previous |", "|---|---|---|"]
    for key, value in summary.items():
        before = previous["summary"].get(key, "—") if previous else "—"
        lines.append(f"| {key} | {value} | {before} |")
    lines += ["", "## Cases", "", "| id | type | top5 | correct | answer |", "|---|---|---|---|---|"]
    for r in rows:
        answer = r["result"]["answer"].replace("\n", " ").replace("|", "\\|")[:160]
        lines.append(f"| {r['id']} | {r['type']} | {r['grade']['retrieval_hit_top5']} | {r['grade']['correct']} | {answer} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--cases", type=Path, default=Path(__file__).parent / "questions.jsonl")
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--impl", choices=["handwritten", "llamaindex"], default="handwritten",
                        help="which flow answers: the hand-written one or the LlamaIndex rebuild (step 9)")
    parser.add_argument("--precise", action="store_true",
                        help="precise mode: question rewriting and the larger answer model")
    parser.add_argument("--closed-book", action="store_true",
                        help="ask the model without any excerpts, to see what it already knows")
    args = parser.parse_args()
    if args.precise and (args.impl != "handwritten" or args.closed_book):
        parser.error("--precise works only with the hand-written flow")

    if args.impl == "llamaindex":
        from rag import llamaindex_flow
        answer = llamaindex_flow.answer
    else:
        answer = pipeline.answer
    previous = json.loads(args.compare.read_text()) if args.compare else None
    RUNS.mkdir(exist_ok=True)
    stem = RUNS / f"{datetime.now():%Y%m%d-%H%M%S}-{args.label}"
    meta = run_meta(args)
    rows: list[dict] = []

    def save_run(complete: bool) -> dict:
        summary = summarize(rows)
        save(stem.with_suffix(".json"),
             {"label": args.label, "complete": complete, "meta": meta, "summary": summary, "rows": rows})
        return summary

    cases = load_cases(args.cases)
    with store.connect() as conn:
        for number, case in enumerate(cases, 1):
            if args.closed_book:
                result = pipeline.answer_closed_book(case["question"])
            else:
                result = answer(case["question"], conn, **({"precise": True} if args.precise else {}))
            rows.append({"id": case["id"], "type": case["type"],
                         "grade": grade(case, result, args.closed_book), "result": asdict(result)})
            save_run(complete=False)
            print(f"{number}/{len(cases)} {case['id']}", flush=True)

    summary = save_run(complete=True)
    stem.with_suffix(".md").write_text(report(args.label, summary, rows, previous))
    print(json.dumps(summary, indent=2))
    print(f"report: {stem.with_suffix('.md')}")


if __name__ == "__main__":
    main()
