"""LLM provider contract. Providers are swappable; the RAG layer depends only on this."""

from __future__ import annotations

from typing import Protocol


class LLMError(RuntimeError):
    """A provider call failed. `retryable` tells the caller whether a retry may succeed."""

    def __init__(self, message: str, *, retryable: bool) -> None:
        super().__init__(message)
        self.retryable = retryable


class LLMProvider(Protocol):
    name: str

    def generate(self, system: str, user: str) -> str:
        """Return the model's text answer. Raise LLMError on failure."""
        ...
