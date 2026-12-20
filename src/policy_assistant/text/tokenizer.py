"""Tokenizer shared (by contract) with the browser implementation in web/src/core/tokenizer.ts.

Both implementations MUST produce identical tokens. The contract is enforced by the
golden fixture tests/fixtures/tokenizer_cases.json, which is also read by the web tests.
Bumping TOKENIZER_VERSION is required for any behavioural change; the index stores it.
"""

from __future__ import annotations

import re

TOKENIZER_VERSION = "v1"

STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
        "from", "has", "have", "how", "i", "if", "in", "is", "it", "its", "of", "on",
        "or", "that", "the", "their", "there", "this", "to", "was", "what", "when",
        "where", "which", "who", "will", "with", "would", "you", "your",
    }
)  # fmt: skip

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase, split on non-alphanumerics, drop stopwords and single characters."""
    return [t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in STOPWORDS]
