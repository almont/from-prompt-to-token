"""Split a clean document into retrievable pieces (concept: chunking).

Rule (refining T1): split by ## and ### headings, pack paragraphs up to max_words,
cut oversized paragraphs at sentence ends, and keep the heading path with each chunk.
"""

import re
from dataclasses import dataclass

from rag.clean import Document

MAX_WORDS = 250
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Chunk:
    ord: int
    heading_path: str
    text: str
    n_words: int


def _sections(doc: Document):
    """Yield (heading_path, text) for each block between headings."""
    path = [doc.title]
    lines: list[str] = []
    for line in doc.body.splitlines():
        heading = re.match(r"^(#{1,3}) (.+)$", line)
        if heading:
            yield " > ".join(path), "\n".join(lines)
            lines = []
            level, name = len(heading.group(1)), heading.group(2).strip()
            path = [doc.title] if level == 1 else path[: level - 1] + [name]
        else:
            lines.append(line)
    yield " > ".join(path), "\n".join(lines)


def _split_long(paragraph: str, max_words: int) -> list[str]:
    pieces, current = [], []
    for sentence in _SENTENCE_END.split(paragraph):
        words = sentence.split()
        if current and len(current) + len(words) > max_words:
            pieces.append(" ".join(current))
            current = []
        while len(words) > max_words:  # a single sentence longer than the limit
            pieces.append(" ".join(words[:max_words]))
            words = words[max_words:]
        current += words
    if current:
        pieces.append(" ".join(current))
    return pieces


def chunk_document(doc: Document, max_words: int = MAX_WORDS) -> list[Chunk]:
    chunks: list[Chunk] = []

    def emit(path: str, parts: list[str]) -> None:
        text = "\n\n".join(parts)
        chunks.append(Chunk(len(chunks), path, text, len(text.split())))

    for path, text in _sections(doc):
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        current, count = [], 0
        for paragraph in paragraphs:
            for piece in _split_long(paragraph, max_words) if len(paragraph.split()) > max_words else [paragraph]:
                words = len(piece.split())
                if current and count + words > max_words:
                    emit(path, current)
                    current, count = [], 0
                current.append(piece)
                count += words
        if current:
            emit(path, current)
    return chunks
