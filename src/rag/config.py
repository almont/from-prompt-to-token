"""Settings, overridable with environment variables."""

import os

DATABASE_URL = os.getenv("RAG_DATABASE_URL", "postgresql://rag:rag@127.0.0.1:5433/rag")
OLLAMA_URL = os.getenv("RAG_OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = 768
ANSWER_MODEL = os.getenv("RAG_ANSWER_MODEL", "llama3.2:3b")
PRECISE_MODEL = os.getenv("RAG_PRECISE_MODEL", "qwen3:4b")  # precise mode: this model plus question rewriting
SEARCH_MODE = os.environ.get("RAG_SEARCH", "hybrid")  # lexical | dense | hybrid
REWRITE = os.environ.get("RAG_REWRITE", "0") == "1"  # hybrid search only
REWRITE_MODEL = os.environ.get("RAG_REWRITE_MODEL", "llama3.2:3b")
MIN_SIMILARITY = float(os.environ.get("RAG_MIN_SIMILARITY", "0.55"))  # calibrated in step 4
JUDGE_MODEL = os.environ.get("RAG_JUDGE_MODEL", "qwen3:4b")
USE_JUDGE = os.environ.get("RAG_JUDGE", "1") == "1"
TOP_K = int(os.getenv("RAG_TOP_K", "5"))
REFUSAL = "I could not find this in the knowledge base."
