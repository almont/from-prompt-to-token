"""Turn a Wikipedia-export Markdown file into clean text (concept: data cleaning before chunking)."""

import re
from dataclasses import dataclass

DROPPED_SECTIONS = {
    "references", "external links", "notes", "bibliography", "further reading",
    "see also", "citations", "sources", "footnotes",
}

_FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_SUP = re.compile(r"<sup>.*?</sup>", re.S)
_CITE = re.compile(r"\[\\\[[^\]]*\\\]\]\([^)]*\)")
_LINK_URL = re.compile(r"\[([^\]]*)\]\([^)]*\)")


@dataclass
class Document:
    title: str
    source_url: str | None
    body: str


def _front_matter(text: str) -> tuple[dict[str, str], str]:
    match = _FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip('"')
    return meta, text[match.end():]


def _drop_sections(body: str) -> str:
    kept, skipping = [], False
    for line in body.splitlines():
        if line.startswith("## "):
            skipping = line[3:].strip().lower() in DROPPED_SECTIONS
        if not skipping:
            kept.append(line)
    return "\n".join(kept)


def parse_markdown(text: str, fallback_title: str = "Untitled") -> Document:
    meta, body = _front_matter(text)
    body = _drop_sections(body)
    body = _SUP.sub("", body)
    body = _CITE.sub("", body)
    body = _LINK_URL.sub(r"[\1]", body)
    title = meta.get("title")
    if not title:
        heading = re.search(r"^# (.+)$", body, re.M)
        title = heading.group(1).strip() if heading else fallback_title
    return Document(title=title, source_url=meta.get("source_url"), body=body.strip() + "\n")
