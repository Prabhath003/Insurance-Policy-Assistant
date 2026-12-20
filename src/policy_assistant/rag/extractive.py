"""Deterministic, LLM-free answer used when no model is configured or the model fails."""

from __future__ import annotations

from policy_assistant.index.bm25 import Hit

MAX_EXCERPT_CHARS = 600


def extractive_answer(hits: list[Hit]) -> str:
    lines = []
    for i, hit in enumerate(hits, start=1):
        c = hit.chunk
        text = c.text
        if len(text) > MAX_EXCERPT_CHARS:
            text = text[:MAX_EXCERPT_CHARS].rsplit(" ", 1)[0] + "..."
        lines.append(f"[S{i}] {c.policy_id}: {' > '.join(c.section_path)}\n{text}")
    return "\n\n".join(lines)
