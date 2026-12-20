"""End-to-end build: Markdown corpus directory -> chunks -> BM25 index JSON for one payer."""

from __future__ import annotations

import logging
from pathlib import Path

from policy_assistant.index.bm25 import build_index
from policy_assistant.index.serialize import write_index
from policy_assistant.ingest.chunking import DEFAULT_MAX_CHARS, chunk_document
from policy_assistant.ingest.payers import PayerConfig
from policy_assistant.models import Chunk
from policy_assistant.text.markdown_loader import load_markdown_document

log = logging.getLogger(__name__)


def load_corpus(corpus_dir: Path, payer_id: str, max_chars: int = DEFAULT_MAX_CHARS) -> list[Chunk]:
    files = sorted(corpus_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"no Markdown policy files in {corpus_dir}")
    chunks: list[Chunk] = []
    for path in files:
        doc = load_markdown_document(path, payer_id=payer_id)
        chunks.extend(chunk_document(doc, max_chars=max_chars))
    # Renumber ids so chunk ids are unique across documents.
    return [
        Chunk(
            id=f"{payer_id}:{n}",
            payer_id=c.payer_id,
            policy_id=c.policy_id,
            title=c.title,
            section_path=c.section_path,
            text=c.text,
            source_url=c.source_url,
        )
        for n, c in enumerate(chunks)
    ]


def build_payer_index(payer: PayerConfig, corpus_dir: Path, out_path: Path) -> int:
    chunks = load_corpus(corpus_dir, payer.id)
    index = build_index(
        payer_id=payer.id,
        payer_name=payer.name,
        disclaimer=payer.disclaimer,
        chunks=chunks,
    )
    write_index(index, out_path)
    log.info("wrote %d chunks for %s to %s", len(chunks), payer.id, out_path)
    return len(chunks)
