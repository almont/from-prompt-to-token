"""Grounding checks (concept): an answer must point at the excerpts it came from."""

import re

from rag import config

CITATION = re.compile(r"\[(\d+)\]")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


LEADING_CITATIONS = re.compile(r"^((?:\s*\[\d+\])+)\s*")


def _sentences(answer: str) -> list[str]:
    """Split into sentences, giving each citation to the sentence it belongs to.

    Small models write both "Fact. [1] Next fact. [2]" and "[1] Fact. [2] Next fact.".
    Citations right after a period go to the previous sentence while it has none.
    """
    sentences: list[str] = []
    for piece in SENTENCE_END.split(answer.strip()):
        lead = LEADING_CITATIONS.match(piece)
        if lead and sentences and not CITATION.search(sentences[-1]):
            sentences[-1] += " " + lead.group(1).strip()
            piece = piece[lead.end():]
        if piece.strip() and CITATION.sub("", piece).strip():
            sentences.append(piece)
        elif piece.strip() and sentences:
            sentences[-1] += " " + piece
        elif piece.strip():
            sentences.append(piece)
    return sentences


def check_citations(answer: str, n_chunks: int) -> bool:
    """Valid if the answer is the refusal, or every sentence cites an excerpt number 1..n_chunks."""
    if answer.strip() == config.REFUSAL:
        return True
    sentences = _sentences(answer)
    if not sentences:
        return False
    for sentence in sentences:
        numbers = [int(n) for n in CITATION.findall(sentence)]
        if not CITATION.sub("", sentence).strip() or not numbers or not all(1 <= n <= n_chunks for n in numbers):
            return False
    return True
