"""A tiny knowledge base: load policy documents, split them into chunks, retrieve with BM25.

This is the "R" in RAG, small enough to read in five minutes. Real systems use a
vector database or a search service (Azure AI Search, Vertex AI Search, Elastic,
pgvector), but the ideas are the same: chunk, index, retrieve, cite.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from . import KB_DIR

STOPWORDS = set(
    "a an and are as at be by can do does for from how i in is it my of on or the to what when where which who "
    "with you your we our this that should must get".split()
)


def _stem(word: str) -> str:
    """Very light stemming so 'contractors' matches 'contractor' and 'locked' matches 'locks'."""
    if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    if len(word) > 5 and word.endswith("ed"):
        return word[:-2]
    return word


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem(w) for w in words if w not in STOPWORDS]


@dataclass
class Chunk:
    doc: str          # file name, used as the citation
    title: str        # first heading of the document
    text: str
    tokens: list[str] = field(default_factory=list)

    @property
    def cite(self) -> str:
        return f"[{self.doc}]"


def load_chunks(kb_dir: Path = KB_DIR) -> list[Chunk]:
    """One chunk per bullet or table row, each prefixed with the document title.

    Small, self-contained chunks retrieve better than whole pages. Keeping the
    title on every chunk is a cheap form of "contextual retrieval".
    """
    chunks: list[Chunk] = []
    for path in sorted(kb_dir.glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        title = lines[0].lstrip("# ").strip() if lines else path.stem
        for line in lines[1:]:
            line = line.strip()
            if not line or line.startswith("Owner:") or set(line) <= set("|-: "):
                continue
            if line.startswith("| Priority"):
                continue
            text = line.lstrip("- ").strip()
            body = f"{title}: {text}"
            chunks.append(Chunk(doc=path.name, title=title, text=text, tokens=tokenize(body)))
    return chunks


class BM25:
    """Okapi BM25 ranking over chunks. k1 and b are the usual defaults."""

    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.avgdl = sum(len(c.tokens) for c in chunks) / max(len(chunks), 1)
        df: Counter[str] = Counter()
        for c in chunks:
            df.update(set(c.tokens))
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def score(self, query: list[str], chunk: Chunk) -> float:
        tf = Counter(chunk.tokens)
        dl = len(chunk.tokens)
        s = 0.0
        for w in query:
            if w not in tf:
                continue
            num = tf[w] * (self.k1 + 1)
            den = tf[w] + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
            s += self.idf.get(w, 0.0) * num / den
        return s

    def search(self, question: str, k: int = 4, min_score: float = 1.0) -> list[tuple[float, Chunk]]:
        q = tokenize(question)
        scored = [(self.score(q, c), c) for c in self.chunks]
        scored = [x for x in scored if x[0] >= min_score]
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:k]


_INDEX: BM25 | None = None


def index() -> BM25:
    global _INDEX
    if _INDEX is None:
        _INDEX = BM25(load_chunks())
    return _INDEX


def search(question: str, k: int = 4) -> list[Chunk]:
    return [c for _, c in index().search(question, k=k)]
