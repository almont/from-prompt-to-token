"""Split a clean document into retrievable pieces (concept: chunking).

Rule (refining T1): split by ## and ### headings, pack paragraphs up to max_words,
cut oversized paragraphs at sentence ends, and keep the heading path with each chunk.
Chunks under join_below words are joined to a neighbour, because their text alone rarely says
what it is about ("Each one carries a dial with nine timer settings").
"""

import re
from dataclasses import dataclass

from rag.clean import Document

MAX_WORDS = 250
JOIN_BELOW = 40
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Chunk:
    ord: int
    heading_path: str
    text: str
    n_words: int
    sections: list[str]  # heading paths of the parts; more than one when short chunks were joined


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


def _shared_path(paths: list[str]) -> str:
    shared = []
    for names in zip(*(path.split(" > ") for path in paths)):
        if len(set(names)) > 1:
            break
        shared.append(names[0])
    return " > ".join(shared)


def _join_short(chunks: list[Chunk], join_below: int, max_words: int) -> list[Chunk]:
    """Join each short chunk to the one before it (or after it, for the first), within max_words."""
    joined: list[Chunk] = []
    for chunk in chunks:
        last = joined[-1] if joined else None
        if (last and min(last.n_words, chunk.n_words) < join_below
                and last.n_words + chunk.n_words <= max_words):
            sections = last.sections + chunk.sections
            joined[-1] = Chunk(last.ord, _shared_path(sections), f"{last.text}\n\n{chunk.text}",
                               last.n_words + chunk.n_words, sections)
        else:
            joined.append(Chunk(len(joined), chunk.heading_path, chunk.text, chunk.n_words, chunk.sections))
    return joined


def chunk_document(doc: Document, max_words: int = MAX_WORDS, join_below: int = JOIN_BELOW) -> list[Chunk]:
    chunks: list[Chunk] = []

    def emit(path: str, parts: list[str]) -> None:
        text = "\n\n".join(parts)
        chunks.append(Chunk(len(chunks), path, text, len(text.split()), [path]))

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
    return _join_short(chunks, join_below, max_words)
