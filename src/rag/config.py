"""Settings, overridable with environment variables."""

import os

DATABASE_URL = os.getenv("RAG_DATABASE_URL", "postgresql://rag:rag@127.0.0.1:5433/rag")
OLLAMA_URL = os.getenv("RAG_OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = 768
ANSWER_MODEL = os.getenv("RAG_ANSWER_MODEL", "llama3.2:3b")
SEARCH_MODE = os.environ.get("RAG_SEARCH", "lexical")  # lexical | dense | hybrid
TOP_K = int(os.getenv("RAG_TOP_K", "5"))
REFUSAL = "I could not find this in the knowledge base."
