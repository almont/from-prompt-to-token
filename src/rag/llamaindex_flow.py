"""The same RAG flow rebuilt with LlamaIndex (ADR 0001, step 9), for comparison by the same harness.

LlamaIndex does: chunking (MarkdownNodeParser + SentenceSplitter), embeddings (OllamaEmbedding),
storage and keyword search (PGVectorStore, its own table in the same Postgres), RRF fusion
(QueryFusionRetriever) and the LLM call (Ollama).
Kept from the hand-written flow so both sides get the same input and the same rules:
Markdown cleaning (rag.clean) and everything after search (pipeline.finish: minimum similarity,
citation rule, judge).

    uv run python -m rag.llamaindex_flow ingest --list plans/rag-local/corpus-v1.txt docs-extra/counterfactual/*.md
    uv run python -m rag.llamaindex_flow ask "Which real exoplanet did Space.com compare Hoth to?"
"""

import argparse
import time
from functools import cache
from pathlib import Path
from urllib.parse import urlparse

from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.core.llms import ChatMessage
from llama_index.core.node_parser import MarkdownNodeParser, SentenceSplitter
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama
from llama_index.vector_stores.postgres import PGVectorStore

from rag import config, pipeline
from rag.clean import parse_markdown
from rag.store import ScoredChunk

TABLE = "li_chunks"  # PGVectorStore prefixes it: data_li_chunks
MAX_WORDS = 250
CANDIDATES = 20
# Ollama's default; LlamaIndex would otherwise ask for the model's maximum (131k for llama3.2),
# which does not fit next to the model on a 4 GB GPU.
CONTEXT_WINDOW = 4096
NOT_EMBEDDED = ["file", "title", "source_url", "header_path"]


def _heading_path(title: str, node) -> str:
    parents = [p for p in node.metadata.get("header_path", "/").strip("/").split("/") if p]
    first = node.text.split("\n", 1)[0]
    own = [first.lstrip("#").strip()] if first.startswith("#") else []
    parts = parents + own
    if parts and _plain(parts[0]) == _plain(title):  # the H1, often "*Title*" in these exports
        parts = parts[1:]
    return " > ".join([title] + parts)


def _plain(text: str) -> str:
    return text.replace("*", "").replace("_", " ").strip()


def _has_body(text: str) -> bool:
    """A node that is only its heading line has nothing to retrieve."""
    first, _, rest = text.strip().partition("\n")
    return bool(rest.strip()) if first.startswith("#") else bool(first)


def build_nodes(path: Path) -> list:
    """Clean the file like the hand-written flow, then let LlamaIndex split it."""
    doc = parse_markdown(path.read_text(encoding="utf-8"), fallback_title=path.stem)
    sections = MarkdownNodeParser().get_nodes_from_documents([Document(text=doc.body)])
    for node in sections:
        node.metadata = {"file": path.name, "title": doc.title, "source_url": doc.source_url,
                         "heading_path": _heading_path(doc.title, node)}
        node.excluded_embed_metadata_keys = NOT_EMBEDDED
        node.excluded_llm_metadata_keys = NOT_EMBEDDED
    sections = [n for n in sections if _has_body(n.text)]
    # Count words, not tiktoken tokens: same 250-word rule, and no tokenizer download.
    splitter = SentenceSplitter(chunk_size=MAX_WORDS, chunk_overlap=0, tokenizer=str.split)
    return splitter.get_nodes_from_documents(sections)


@cache
def _vector_store() -> PGVectorStore:
    url = urlparse(config.DATABASE_URL)
    return PGVectorStore.from_params(
        host=url.hostname, port=str(url.port), database=url.path.lstrip("/"),
        user=url.username, password=url.password, table_name=TABLE, embed_dim=config.EMBED_DIM,
        hybrid_search=True, text_search_config="english",
        hnsw_kwargs={"hnsw_m": 16, "hnsw_ef_construction": 64, "hnsw_ef_search": 40,
                     "hnsw_dist_method": "vector_cosine_ops"})


@cache
def _embed_model() -> OllamaEmbedding:
    return OllamaEmbedding(model_name=config.EMBED_MODEL, base_url=config.OLLAMA_URL, embed_batch_size=32,
                           query_instruction="search_query: ", text_instruction="search_document: ")


@cache
def _llm() -> Ollama:
    return Ollama(model=config.ANSWER_MODEL, base_url=config.OLLAMA_URL, temperature=0,
                  context_window=CONTEXT_WINDOW, request_timeout=300)


@cache
def _retrievers():
    index = VectorStoreIndex.from_vector_store(_vector_store(), embed_model=_embed_model())
    dense = index.as_retriever(similarity_top_k=CANDIDATES)
    keyword = index.as_retriever(vector_store_query_mode="text_search", similarity_top_k=CANDIDATES)
    fusion = QueryFusionRetriever([dense, keyword], mode="reciprocal_rerank", num_queries=1,
                                  similarity_top_k=config.TOP_K, use_async=False, llm=_llm())
    return dense, fusion


def retrieve(question: str):
    """Return (fused top 5, dense candidates). The dense list gives the similarity for the threshold,
    because RRF replaces each node's score with its fused score."""
    dense, fusion = _retrievers()
    return fusion.retrieve(question), dense.retrieve(question)


def generate(system: str, user: str) -> str:
    messages = [ChatMessage(role="system", content=system), ChatMessage(role="user", content=user)]
    return _llm().chat(messages).message.content


def answer(question: str, conn=None, use_judge: bool | None = None) -> pipeline.Result:
    """Same contract as pipeline.answer, so the harness can run either flow. conn is unused."""
    use_judge = config.USE_JUDGE if use_judge is None else use_judge
    start = time.perf_counter()
    fused, dense = retrieve(question)
    similarity = {n.node.node_id: n.score for n in dense}
    chunks = [ScoredChunk(i, n.node.metadata["file"], n.node.metadata["title"], n.node.metadata.get("source_url"),
                          n.node.metadata["heading_path"], n.node.get_content(),
                          dense_sim=similarity.get(n.node.node_id), rrf=n.score)
              for i, n in enumerate(fused[: config.TOP_K], 1)]
    timings = {"search": (time.perf_counter() - start) * 1000}
    return pipeline.finish(question, chunks, timings, use_judge, generate=generate)


def ingest(paths: list[Path]) -> None:
    """Rebuild the LlamaIndex table from scratch with the given files."""
    store = _vector_store()
    store.clear()
    nodes = [node for path in paths for node in build_nodes(path)]
    print(f"{len(paths)} files, {len(nodes)} nodes")
    VectorStoreIndex(nodes, storage_context=StorageContext.from_defaults(vector_store=store),
                     embed_model=_embed_model(), show_progress=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    ing = sub.add_parser("ingest")
    ing.add_argument("files", nargs="*", type=Path)
    ing.add_argument("--list", type=Path, help="file names, one per line, read from --docs")
    ing.add_argument("--docs", type=Path, default=Path("docs"))
    ask = sub.add_parser("ask")
    ask.add_argument("question")
    args = parser.parse_args()

    if args.command == "ingest":
        paths = list(args.files)
        if args.list:
            names = [line.strip() for line in args.list.read_text().splitlines() if line.strip()]
            paths = [args.docs / name for name in names] + paths
        ingest(paths)
    else:
        result = answer(args.question)
        print(result.answer)
        print(f"refusal_reason: {result.refusal_reason}")
        for i, chunk in enumerate(result.chunks, 1):
            print(f"[{i}] {chunk.heading_path} sim={chunk.dense_sim} rrf={chunk.rrf:.4f}")


if __name__ == "__main__":
    main()
