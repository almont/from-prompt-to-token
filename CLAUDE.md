# CLAUDE.md

Study project: local RAG over Markdown. The goal is learning, so the core flow is hand-written with one function per concept (ADR 0001). Do not add a RAG framework to the core; LlamaIndex comes only in the final comparison step.

## Documents

- Plan, architecture, ADRs, refinement and eval draft: `plans/rag-local/`.
- `docs/` is the knowledge base, not project documentation. Never put project docs there.
- Accepted ADRs bind: change them only with a new superseding ADR.

## Commands (verified 2026-12-23)

- Services: `docker compose up -d` (Postgres on 127.0.0.1:5433, Ollama on 127.0.0.1:11434).
- Install: `uv sync --python 3.13`.
- Unit tests: `uv run pytest -q`.
- End-to-end test: `uv run pytest -q -m integration`.
- Ingest: `uv run python -m rag.ingest docs/Hoth.md`.
- Ask: `uv run python -m rag.pipeline "<question>"`.
- Evals: `uv run python -m evals.harness --label <label> [--compare <run.json>]` (58 cases, about 20 minutes with the judge).
- Ingest v1: `uv run python -m rag.ingest --list plans/rag-local/corpus-v1.txt` (100 docs, 3,150 chunks, takes over 10 minutes). Unchanged files are skipped by hash; after changing `clean` or `chunk`, add `--force`. Run long jobs with `PYTHONUNBUFFERED=1` when redirecting to a log, or the log stays empty until the end.
- Search mode: default `hybrid` (RRF of both); set `RAG_SEARCH=dense` or `RAG_SEARCH=lexical` to compare, e.g. `RAG_SEARCH=dense uv run python -m evals.harness --label dense`. Minimum similarity: `RAG_MIN_SIMILARITY` (default 0.55). Judge: on by default (`qwen3:4b`); `RAG_JUDGE=0` turns it off.
- Counterfactual docs (invented facts, see `docs-extra/counterfactual/README.md`): ingest them on top of v1 with `uv run python -m rag.ingest docs-extra/counterfactual/*.md` (the README is not a document; list the four files).
- Interface: `uv run streamlit run src/rag/app.py` (http://localhost:8501); the judge toggle in the sidebar passes `use_judge` to `pipeline.answer()`. Page tests use Streamlit `AppTest` with a fake `pipeline.answer` (`tests/test_app.py`).
- LlamaIndex flow (step 9, `src/rag/llamaindex_flow.py`, table `data_li_chunks`): ingest with `uv run python -m rag.llamaindex_flow ingest --list plans/rag-local/corpus-v1.txt docs-extra/counterfactual/{Blue_milk,Bacta,Mynock,Thermal_detonator}.md` (rebuilds the table); evaluate with `uv run python -m evals.harness --label llamaindex --impl llamaindex`. It reuses `rag.clean` and `pipeline.finish` (threshold, citation rule, judge), so only chunking, embedding, storage, search, fusion and the LLM call differ.
- Modes: the sidebar offers `Rápido` (the configured defaults) and `Preciso` (question rewriting plus `RAG_PRECISE_MODEL`, default `qwen3:4b`; about 1 minute per question). In code: `pipeline.answer(..., precise=True)`; evals: `uv run python -m evals.harness --label <label> --precise` (about 62 minutes).
- Closed-book baseline: `uv run python -m evals.harness --label closed-book --closed-book`.

## Working rules

- Change one thing at a time and run the harness after each change; compare with the previous run.
- Eval cases in `evals/questions.jsonl` are graded with `must_contain`/`must_not_contain`, no LLM.
- Generation uses temperature 0. The refusal text is fixed in `rag/config.py`.

## Learnings

- psycopg 3: without autocommit, `conn.transaction()` is only a savepoint. `store.connect()` uses autocommit so each document commits on its own.
- The first 10 eval questions reuse words from the articles, so keyword search alone scores 100%. New cases must paraphrase.

- Port 5432 is taken on the dev machine by another service; this project uses 5433.
- GTX 1650 (4 GB): `llama3.2:3b` plus `nomic-embed-text` use about 2.7 GB; the first answer takes ~100 s to load the model, later ones ~1 s.
- Generation time varies from 0.3 s to 7.5 s on warm calls with no model reload in the logs (seen 2026-12-23, cause unknown); do not compare `generate_ms_median` between runs until this is explained.
- Embedding similarity does not tell answerable from unanswerable on-topic questions (q09 scores 0.78, answerable p09 0.59). The 0.55 minimum only stops far off-topic questions; see `plans/rag-local/refining.md`.
- Prompt tuning on `llama3.2:3b` is noisy: two rewrites of the system prompt (runs `prompt-v2`, `prompt-v3`) fixed one case and broke another, and the model started copying excerpt headings ("[1] Hoth > Scientific accuracy."). The original prompt is kept.
- `qwen3:4b` as judge: Ollama `format: "json"` with `think: false` loops until Ollama aborts ("token repeat limit reached"); a JSON schema in `format` works (~2 s warm). With thinking on it takes ~17 s.
- The judge does not fit on the 4 GB GPU next to the answer model: Ollama swaps models on every question (96 loads in 10 minutes), so a 20-case run with the judge takes over 10 minutes (median generate 10.6 s, judge 14.6 s).
- After a reboot Ollama may fail GPU discovery and fall back to CPU (log: "GPU discovery watchdog timed out"); `docker compose restart ollama` fixed it.
- The judge (`qwen3:4b`) passed 2 unsupported answers out of 23 in run `counterfactual-33`: c06 ("two wings" from memory, excerpt only says "winged") and c01 ("produces" where the excerpt says "ships"). It is not a guarantee.
- Giving the judge only the excerpts the answer cites (run `judge-cited-only`) fixed neither c06 nor c01 and blocked two correct answers that cited the wrong excerpt (answers 72.2% → 61.1%). The judge is lenient with paraphrase, not misled by extra excerpts; the change was discarded.
- LlamaIndex (core 0.14.26, vector-stores-postgres 0.10.0, read in the installed source 2026-12-23): `PGVectorStore` "hybrid" mode concatenates dense and keyword results and drops duplicates, with no fusion; RRF needs `QueryFusionRetriever(mode="reciprocal_rerank", num_queries=1)`, which also replaces each node's score, so the dense similarity for the threshold comes from a separate dense retrieval.
- LlamaIndex `Ollama` sets `num_ctx` to the model's maximum (131k for llama3.2) unless `context_window` is given; the flow fixes 4096, Ollama's default. `SentenceSplitter` downloads the tiktoken tokenizer unless given one; the flow counts words (`tokenizer=str.split`).
- LlamaIndex run `llamaindex`: same retrieval hit rate (84.6%) as the hand-written flow, answers 61.1% vs 72.2%, counterfactual 75% vs 62.5%. `MarkdownNodeParser` keeps the `## Section` line in node text, and with the heading path also prepended the 3B model copied excerpt headings in 3 answers (none in the hand-written flow).
- Runs are deterministic: with temperature 0 and the same input, `set58-a` and `set58-b` matched on all 58 cases, and the 33 old cases matched `counterfactual-33`. Repeating a run does not measure noise. Exception: in run `drop-repeated`, n08 had the same prompt as in `tie-break` and one word of the answer changed (grade unchanged, cause unknown), so repeat a flipped case before blaming the change. What changes results is sensitivity to input: a small change in excerpt text (run `clean-no-brackets`, link brackets removed) flipped 4 of 33 cases, 2 each way. Treat differences of 1–2 cases from any input change as within that sensitivity; the step 9 gap (72.2% vs 61.1%) is within it. Heading copying ("[n] heading path") is a 3B-model habit, seen without LlamaIndex too.
- Eval set has 58 cases since 2026-12-23 (34 answerable, 12 counterfactual, 12 refusal; reference runs `set58-a`/`set58-b`). On-topic refusals (`r06`–`r10`) pass the 0.55 gate, so only the model and judge can refuse them; r09 fails because the model answers an adjacent question with a supported sentence and the judge approves it. The judge checks support, not whether the answer addresses the question.
- CI installs with `UV_LINK_MODE=copy`: nltk (used by LlamaIndex) refuses hardlinked data files, and uv hardlinks from its cache on the runner.
- The answer model gets excerpts as `[n]`, then `Source: <heading path>`, then the text (`pipeline.build_answer_message`); the judge still gets `[n] <heading path>` (`build_user_message`). Run `source-line` vs `set58-a`: same answers (70.6%), counterfactual 58.3% → 66.7%, refusals 91.7% → 100%, wrong answers delivered 3 → 0, because the model refuses on its own more often (17 → 21). The variant `section-line` (same layout, word `Section:`) gained the same cases, so the effect comes from the layout, not the word.
- `qwen3:4b` as answer model (`RAG_ANSWER_MODEL=qwen3:4b`, run `answer-qwen3`, 54 minutes): same chunk lists as `tie-break`, answers 70.6% → 73.5% (4 gained, 3 lost), other metrics equal, generate median 10 s → 40 s. Not adopted: one extra case is within the sensitivity. The 3 losses (q01, n02, n08) had the right fact and were blocked by the citation rule; in q01 and n08 the model appended the refusal sentence to a correct answer.
- `qwen3:4b` answering with `think: false` writes its reasoning into the answer; leave thinking on (Ollama's default when `think` is not sent). Long reasoning can fill the 4,096-token context: Ollama then drops the oldest half, excerpts included, so `ollama.chat` sends `shift: false` and generation stops there. The empty answer fails the citation rule and becomes a refusal (n04).
- Query rewriting (`RAG_REWRITE=1`, off by default, hybrid search only; run `rewrite`): `llama3.2:3b` rewrites the question, and the results of both versions are fused. Top 5 82.6% → 87.0% (n04, n15), answers equal at 70.6% (3 gained, 3 lost), wrong answers delivered 0 → 1 (p03, "Kepler-16b", approved by the judge). Searching only with the rewritten question is worse (33 of 46 against 38), because the model invents names. The threshold uses only the original question's similarity: the rewrite turns any question into a Star Wars one.
- Rewriting plus `qwen3:4b` (`RAG_REWRITE=1 RAG_ANSWER_MODEL=qwen3:4b`, run `combo-qwen3`, 61 minutes, about 1 minute per question): best answers so far, 79.4% (27 of 34), but refusals 100% → 91.7%: q09 ("born") was answered with the homeworld and the judge approved. Not the default. In q01, n01, n04, n10 and n11 the right fact was in the answer and one uncited sentence made the citation rule block all of it. The rewrite keeps its own model (`RAG_REWRITE_MODEL`, `llama3.2:3b`), so changing the answer model does not change the search.
- The citation rule split sentences after initials ("J. J. Abrams. [2]") and blocked correct answers; fixed on 2026-12-28. Replayed on all saved runs, only n04 in `rewrite` and q07 in `llamaindex` change, so `tie-break` stays valid as the reference.
- Citation rule since 2026-12-28 (`grounding.keep_cited`): uncited sentences and copied headings are dropped, and only the cited ones go to the judge and the user; an answer that also contains the refusal sentence is refused (without this, p01 in `combo-qwen3` delivers a wrong aircraft that the judge approves). Replayed on saved answers: `tie-break` unchanged, `answer-qwen3` 25 → 26, `combo-qwen3` 27 → 30 of 34. Cost: q02 in `rewrite` loses its key sentence and delivers a true sentence that does not answer the question. `raw_answer` keeps the full text.
- Reference runs: `tie-break` for the fast mode (70.6% answers, 0 wrong delivered) and `precise-mode` for the precise mode (88.2%, 1 wrong delivered: q09). `precise-mode` gave the same raw answers as `combo-qwen3` on all 58 cases, so its gain comes only from the new citation rule.
- The judge is not fully repeatable either: on the same q02 text it answered `false` once and `true` 9 times.
- Known judge misses: c06, c01 (`counterfactual-33`), r09 (`set58-a`), p03 (`rewrite`), n06 in `section-line` (model read "M. K. Nepali", a voice actor's name, as "Nepalese language" and the judge approved).
- Asking the judge whether the answer addresses the question failed (run `judge-on-question`, discarded): in the same call as the support check it stopped catching a partly invented answer; as a separate call (question and answer only, `think=False`) it blocked two correct, direct answers (p09, c07) and caught nothing. Answers 70.6% → 67.6%. Do not retry without thinking or a larger judge.
- Embedding each chunk with the article's first prose sentence (run `article-context`, discarded) fixed none of the 4 retrieval misses (n04, n15, c09, c12); answers 70.6% → 55.9%, wrong answers delivered 0 → 3. The re-ingest is unlikely to explain the drop: reordered ties changed no grade in run `tie-break`. A probe that scores only the target chunks is not enough; judge such changes with a full run.
- Both searches break ties by file and chunk position. Before 2026-12-27 they did not: 56 of 58 cases have `ts_rank` ties in the top 21, so re-ingesting (or another `LIMIT`) reordered results with the same code. Run `tie-break` changed 10 chunk lists vs `source-line` but no grade or refusal reason. Reference run for new experiments: `tie-break`. When probing search by hand, use the flow's `LIMIT` (20).
- `Anakin_Skywalker.md` and `Darth_Vader.md` share 40 identical chunks; duplicates take two of the five slots in q10, p06 and n07. Keeping only the best ranked copy of each text (run `drop-repeated`, discarded) changed only those three lists: q10 and p06 stayed correct and n07 became a refusal, because the freed slot went to another casting excerpt and the 3B model refused with the right excerpt still in the top 5 (4 of 4 repeats). Answers 70.6% → 67.6%.
- Dense search is exact at this size: Postgres picks a sequential scan over the HNSW index, and results matched a forced exact scan on all 58 cases. Question embeddings are repeatable on one device but differ slightly between CPU and GPU (similarity shifts up to 0.001), and Ollama picks the device by free memory; across four runs on one store this never changed a chunk list.
