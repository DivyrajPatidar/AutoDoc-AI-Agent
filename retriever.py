"""
retriever.py — Simple RAG (Retrieval-Augmented Generation)

This is the mandatory "Simple RAG" engineering feature. Instead of a vector
database, retrieval is done via keyword overlap scoring against a small local
knowledge base of style/structure guides (knowledge/*.md). Each guide has a
YAML-ish frontmatter block declaring its doc_type and keywords, which we parse
with plain string ops (no extra dependency needed for this scope).

Why keyword matching instead of embeddings: the knowledge base is tiny (4
documents), so a full embedding pipeline would add latency and a dependency
(e.g. sentence-transformers) for no real retrieval-quality benefit at this
scale. Keyword overlap is deterministic, fast, and easy to explain/debug —
appropriate tradeoff for the size of this corpus.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

KNOWLEDGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knowledge")


@dataclass
class KnowledgeDoc:
    doc_type: str
    keywords: list[str]
    content: str
    source: str


def _parse_frontmatter(raw: str) -> tuple[dict, str]:
    """Extract the '---\\nkey: value\\n---' header block, return (meta, body)."""
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.DOTALL)
    if not match:
        return {}, raw
    header, body = match.group(1), match.group(2)
    meta: dict = {}
    for line in header.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, body


def load_knowledge_base() -> list[KnowledgeDoc]:
    docs: list[KnowledgeDoc] = []
    if not os.path.isdir(KNOWLEDGE_DIR):
        return docs
    for fname in sorted(os.listdir(KNOWLEDGE_DIR)):
        if not fname.endswith(".md"):
            continue
        path = os.path.join(KNOWLEDGE_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        meta, body = _parse_frontmatter(raw)
        keywords = [k.strip().lower() for k in meta.get("keywords", "").split(",") if k.strip()]
        docs.append(
            KnowledgeDoc(
                doc_type=meta.get("doc_type", "general"),
                keywords=keywords,
                content=body.strip(),
                source=fname,
            )
        )
    return docs


def retrieve(request_text: str, top_k: int = 1) -> list[KnowledgeDoc]:
    """
    Score each knowledge doc by keyword overlap with the request text and
    return the top_k highest scoring docs. Falls back to the 'general' doc
    if nothing scores above zero.
    """
    docs = load_knowledge_base()
    if not docs:
        return []

    request_lower = request_text.lower()
    scored: list[tuple[int, KnowledgeDoc]] = []
    for doc in docs:
        score = sum(1 for kw in doc.keywords if kw in request_lower)
        scored.append((score, doc))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    top = [doc for score, doc in scored if score > 0][:top_k]
    if top:
        return top

    fallback = [doc for doc in docs if doc.doc_type == "general"]
    return fallback[:top_k] if fallback else docs[:top_k]
