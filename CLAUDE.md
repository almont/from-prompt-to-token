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
- Evals: `uv run python -m evals.harness --label <label> [--compare <run.json>]`.
- Ingest v1: `uv run python -m rag.ingest --list plans/rag-local/corpus-v1.txt` (100 docs, 3,150 chunks, takes over 10 minutes).
- Search mode: default `hybrid` (RRF of both); set `RAG_SEARCH=dense` or `RAG_SEARCH=lexical` to compare, e.g. `RAG_SEARCH=dense uv run python -m evals.harness --label dense`. Minimum similarity: `RAG_MIN_SIMILARITY` (default 0.55). Judge: on by default (`qwen3:4b`); `RAG_JUDGE=0` turns it off.
- Counterfactual docs (invented facts, see `docs-extra/counterfactual/README.md`): ingest them on top of v1 with `uv run python -m rag.ingest docs-extra/counterfactual/*.md` (the README is not a document; list the four files).
- Interface: `uv run streamlit run src/rag/app.py` (http://localhost:8501); the judge toggle in the sidebar passes `use_judge` to `pipeline.answer()`. Page tests use Streamlit `AppTest` with a fake `pipeline.answer` (`tests/test_app.py`).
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
