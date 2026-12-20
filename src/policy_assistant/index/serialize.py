"""Read and write the JSON index format consumed by the browser app.

The on-disk schema is versioned (SCHEMA_VERSION). Readers must reject unknown versions
rather than guess, so an old demo bundle can never silently answer with a new format.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from policy_assistant.models import SCHEMA_VERSION, Chunk, IndexArtifact, Posting


class IndexFormatError(ValueError):
    """Raised when an index file is malformed or uses an unsupported schema version."""


def to_json_dict(index: IndexArtifact) -> dict[str, Any]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "payerId": index.payer_id,
        "payerName": index.payer_name,
        "disclaimer": index.disclaimer,
        "tokenizerVersion": index.tokenizer_version,
        "k1": index.k1,
        "b": index.b,
        "averageChunkLength": round(index.average_chunk_length, 6),
        "chunkLengths": index.chunk_lengths,
        "chunks": [
            {
                "id": c.id,
                "policyId": c.policy_id,
                "title": c.title,
                "sectionPath": list(c.section_path),
                "text": c.text,
                "sourceUrl": c.source_url,
            }
            for c in index.chunks
        ],
        "postings": {
            term: [[p.chunk_index, p.term_frequency] for p in plist]
            for term, plist in sorted(index.postings.items())
        },
    }


def write_index(index: IndexArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(to_json_dict(index), ensure_ascii=False, separators=(",", ":")))
    tmp.replace(path)  # atomic on POSIX: readers never observe a partial file


def read_index(path: Path) -> IndexArtifact:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IndexFormatError(f"cannot read index {path}: {exc}") from exc
    if raw.get("schemaVersion") != SCHEMA_VERSION:
        raise IndexFormatError(
            f"unsupported schemaVersion {raw.get('schemaVersion')!r} (expected {SCHEMA_VERSION})"
        )
    try:
        chunks = [
            Chunk(
                id=c["id"],
                payer_id=raw["payerId"],
                policy_id=c["policyId"],
                title=c["title"],
                section_path=tuple(c["sectionPath"]),
                text=c["text"],
                source_url=c["sourceUrl"],
            )
            for c in raw["chunks"]
        ]
        postings = {
            term: [Posting(int(i), int(tf)) for i, tf in plist]
            for term, plist in raw["postings"].items()
        }
        return IndexArtifact(
            payer_id=raw["payerId"],
            payer_name=raw["payerName"],
            disclaimer=raw["disclaimer"],
            tokenizer_version=raw["tokenizerVersion"],
            k1=float(raw["k1"]),
            b=float(raw["b"]),
            chunks=chunks,
            postings=postings,
            chunk_lengths=[int(n) for n in raw["chunkLengths"]],
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise IndexFormatError(f"malformed index {path}: {exc}") from exc
