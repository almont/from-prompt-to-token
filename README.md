# from-prompt-to-token

A local RAG (retrieval-augmented generation) system over Markdown files, written by hand to learn how each piece works: chunking, embeddings, a vector database, keyword, semantic and hybrid search, prompts, grounding checks and evals.

Everything runs on one machine: PostgreSQL with pgvector and Ollama in Docker, and the Python app directly on the host.

## Status

All steps (0 to 9) of [the refinement](plans/rag-local/refining.md) are done: hybrid search (embeddings + keywords, RRF), minimum similarity, citation rule, LLM judge, an eval harness with 58 tuning cases and 24 held-out cases, a Streamlit interface, and the same flow rebuilt with LlamaIndex for comparison (`src/rag/llamaindex_flow.py`).

There are two answer modes. **Fast** (the default) answers with `llama3.2:3b`. **Precise** also rewrites the question for search and answers with `qwen3:4b`, at about one minute per question on a 4 GB GPU.

| Metric | Goal | Fast | Precise |
|---|---|---|---|
| Right excerpt in top 5 | 80% | 89.1% (41 of 46) | 93.5% (43 of 46) |
| Correct answers | 80% | 70.6% (24 of 34) | 85.3% (29 of 34) |
| Correct refusals | 100% | 100% (12 of 12) | 91.7% (11 of 12) |

These are the 58 tuning cases (runs `join-short` and `join-short-precise`), so they are optimistic: on the held-out cases, correct answers were 57.1% (8 of 14, fast) and 78.6% (11 of 14, precise). See [evals-holdout.md](plans/rag-local/evals-holdout.md). Neither mode meets all three goals.

Design documents live in [plans/rag-local/](plans/rag-local/).

## Knowledge base

`docs/` holds Markdown pages exported from English Wikipedia (CC BY-SA 4.0). Only the 100 articles listed in [plans/rag-local/corpus-v1.txt](plans/rag-local/corpus-v1.txt) are tracked in git; the rest of `docs/` is ignored.

`docs-extra/counterfactual/` holds four documents with invented facts, to check that answers come from the excerpts and not from what the model already knows. The evals need them.

## Run it

Requirements: Docker with NVIDIA GPU access, [uv](https://docs.astral.sh/uv/).

```sh
docker compose up -d
docker compose exec ollama ollama pull llama3.2:3b           # answers, question rewriting
docker compose exec ollama ollama pull nomic-embed-text      # embeddings
docker compose exec ollama ollama pull qwen3:4b              # judge, precise answers
uv sync --python 3.13

# knowledge base: 100 articles and the 4 invented documents, over 10 minutes the first time
uv run python -m rag.ingest --list plans/rag-local/corpus-v1.txt docs-extra/counterfactual/{Blue_milk,Bacta,Mynock,Thermal_detonator}.md

uv run python -m rag.pipeline "Which real exoplanet did Space.com compare Hoth to?"
uv run streamlit run src/rag/app.py    # interface on http://localhost:8501
uv run python -m evals.harness --label my-run [--precise] [--compare evals/runs/<previous>.json]
```

Ingestion skips unchanged files. After changing the cleaning or chunking code, or updating to a version that did, add `--force`. To also remove documents that are no longer in the command, add `--prune`: it deletes every stored document you did not name, including the invented ones if you leave them out.

Postgres listens on `127.0.0.1:5433` and Ollama on `127.0.0.1:11434`. Override with `RAG_DATABASE_URL` and `RAG_OLLAMA_URL`.

## Compare two answer models

One command runs the 58 tuning questions three times per model, changing only the model that writes the answer, and writes [evals/model-comparison.md](evals/model-comparison.md):

```sh
export RAG_ANTHROPIC_API_KEY=...            # only for API models; never stored
uv run python -m evals.compare_models       # llama3.2:3b (local) against claude-haiku-5-5 (API)
```

- Choose the pair with `--model-a` and `--model-b` (`ollama:<model>`, `anthropic:<model>` or `claude-code:<model>`). Each model needs an entry in [evals/models.json](evals/models.json) with its prices and the date they were checked.
- Temperature is 1 for both, because the API accepts no other value. The judge (`RAG_JUDGE_MODEL`, default `qwen3:4b`) must not be one of the two models.
- With an API model, the excerpts and questions are sent to that provider and each run is billed: 171 calls, about US$ 0.05 with `claude-haiku-5-5`.
- Without an API key, `--model-b claude-code:claude-haiku-5-5` runs Haiku through [Claude Code](https://code.claude.com/docs) and counts against your Claude subscription. Claude Code adds text to the prompt and cannot turn Haiku's thinking off, so tokens, costs and times are estimates.
- Raw results go to `evals/runs/<stamp>-compare-<a|b>-<repetition>.json`, saved after every question. `--resume <stamp>` continues a stopped run, `--side a` runs one model only, and `--report <stamp>` rewrites the report. The "Recommendation" section is written by hand and is kept.

## Tests

```sh
uv run pytest -q                 # unit tests (also in CI)
uv run pytest -q -m integration  # end to end; needs the services and models
```
