"""BM25 index build and search.

The scoring formula is intentionally simple and mirrored exactly in
web/src/core/bm25.ts so that the browser demo and the Python CLI rank identically.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from policy_assistant.models import Chunk, IndexArtifact, Posting
from policy_assistant.text.tokenizer import TOKENIZER_VERSION, tokenize

DEFAULT_K1 = 1.5
DEFAULT_B = 0.75


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


def build_index(
    payer_id: str,
    payer_name: str,
    disclaimer: str,
    chunks: list[Chunk],
    k1: float = DEFAULT_K1,
    b: float = DEFAULT_B,
) -> IndexArtifact:
    postings: dict[str, list[Posting]] = {}
    lengths: list[int] = []
    for position, chunk in enumerate(chunks):
        terms = tokenize(chunk.text + " " + " ".join(chunk.section_path))
        lengths.append(len(terms))
        for term, freq in Counter(terms).items():
            postings.setdefault(term, []).append(Posting(position, freq))
    for plist in postings.values():
        plist.sort(key=lambda p: p.chunk_index)
    return IndexArtifact(
        payer_id=payer_id,
        payer_name=payer_name,
        disclaimer=disclaimer,
        tokenizer_version=TOKENIZER_VERSION,
        k1=k1,
        b=b,
        chunks=list(chunks),
        postings=postings,
        chunk_lengths=lengths,
    )


def search(index: IndexArtifact, query: str, top_k: int = 5) -> list[Hit]:
    """Return up to `top_k` chunks with positive BM25 score, best first."""
    if top_k < 1:
        raise ValueError("top_k must be >= 1")
    terms = list(dict.fromkeys(tokenize(query)))  # unique, order preserved
    if not terms or not index.chunks:
        return []

    doc_count = len(index.chunks)
    avg_len = index.average_chunk_length or 1.0
    scores: dict[int, float] = {}
    for term in terms:
        plist = index.postings.get(term)
        if not plist:
            continue
        df = len(plist)
        idf = math.log(1 + (doc_count - df + 0.5) / (df + 0.5))
        for posting in plist:
            tf = posting.term_frequency
            length = index.chunk_lengths[posting.chunk_index]
            norm = (
                tf * (index.k1 + 1) / (tf + index.k1 * (1 - index.b + index.b * length / avg_len))
            )
            scores[posting.chunk_index] = scores.get(posting.chunk_index, 0.0) + idf * norm

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:top_k]
    return [Hit(chunk=index.chunks[i], score=round(s, 6)) for i, s in ranked if s > 0]
