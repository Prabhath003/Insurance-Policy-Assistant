"""Structure-aware chunking.

Chunks never cross a section boundary. A section's paragraphs are packed greedily up to
`max_chars`; a single oversized paragraph is split on sentence boundaries, then hard-split.
Every chunk carries its full section path so answers can cite "Policy > Section > Subsection".
"""

from __future__ import annotations

import re

from policy_assistant.models import Chunk, Document

DEFAULT_MAX_CHARS = 1200
_SENTENCE_RE = re.compile(r"(?<=[.;:!?])\s+")


def _split_long(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    pieces: list[str] = []
    current = ""
    for sentence in _SENTENCE_RE.split(text):
        while len(sentence) > max_chars:  # no sentence boundary available: hard split
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:max_chars])
            sentence = sentence[max_chars:]
        candidate = f"{current} {sentence}".strip()
        if len(candidate) > max_chars and current:
            pieces.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def chunk_document(doc: Document, max_chars: int = DEFAULT_MAX_CHARS) -> list[Chunk]:
    if max_chars < 100:
        raise ValueError("max_chars must be at least 100")

    sections: list[tuple[tuple[str, ...], list[str]]] = []
    heading_stack: list[tuple[int, str]] = []
    current_path: tuple[str, ...] = ()
    current_paras: list[str] = []

    def close_section() -> None:
        if current_paras:
            sections.append((current_path, list(current_paras)))
            current_paras.clear()

    for block in doc.blocks:
        if block.kind == "heading":
            close_section()
            while heading_stack and heading_stack[-1][0] >= block.level:
                heading_stack.pop()
            heading_stack.append((block.level, block.text))
            current_path = tuple(text for _, text in heading_stack)
        else:
            current_paras.append(block.text)
    close_section()

    chunks: list[Chunk] = []
    for path, paragraphs in sections:
        buffer = ""
        texts: list[str] = []
        for para in paragraphs:
            for piece in _split_long(para, max_chars):
                candidate = f"{buffer}\n\n{piece}" if buffer else piece
                if len(candidate) > max_chars and buffer:
                    texts.append(buffer)
                    buffer = piece
                else:
                    buffer = candidate
        if buffer:
            texts.append(buffer)
        for text in texts:
            index = len(chunks)
            chunks.append(
                Chunk(
                    id=f"{doc.payer_id}:{doc.policy_id}:{index}",
                    payer_id=doc.payer_id,
                    policy_id=doc.policy_id,
                    title=doc.title,
                    section_path=(doc.title,) + path,
                    text=text,
                    source_url=doc.source_url,
                )
            )
    return chunks
