"""Runtime configuration from environment variables.

Secrets are never read from files in the repository.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None
    gemini_model: str
    payers_dir: str
    corpus_dir: str
    index_dir: str

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        e = os.environ if env is None else env
        return cls(
            gemini_api_key=e.get("GEMINI_API_KEY") or None,
            gemini_model=e.get("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            payers_dir=e.get("PAYERS_DIR", "payers"),
            corpus_dir=e.get("CORPUS_DIR", "data/corpus"),
            index_dir=e.get("INDEX_DIR", "web/public/data"),
        )
