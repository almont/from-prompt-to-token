"""Query rewriting (concept): ask the LLM for the question in the knowledge base's own words."""

from rag import config, ollama

REWRITE_PROMPT = """You rewrite questions to search a Star Wars encyclopedia.
Rewrite the question using the names and terms such an encyclopedia would use, replacing descriptions with the proper names they refer to.
Keep the meaning. Do not answer the question. Reply with the rewritten question only."""


def rewrite_question(question: str) -> str:
    """Used only to search, next to the original question: the model often invents names."""
    return ollama.chat(REWRITE_PROMPT, question, model=config.REWRITE_MODEL).strip()
