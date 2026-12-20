"""Domain models. Plain dataclasses keep the JSON index format explicit and dependency-free."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Block:
    """A structural unit of a policy document: a heading or a paragraph/list item."""

    kind: str  # "heading" | "paragraph"
    text: str
    level: int = 0  # heading level (1-6); 0 for paragraphs


@dataclass(frozen=True)
class Document:
    payer_id: str
    policy_id: str
    title: str
    source_url: str
    blocks: tuple[Block, ...]


@dataclass(frozen=True)
class Chunk:
    id: str
    payer_id: str
    policy_id: str
    title: str
    section_path: tuple[str, ...]
    text: str
    source_url: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["section_path"] = list(self.section_path)
        return data


@dataclass
class Posting:
    chunk_index: int
    term_frequency: int


@dataclass
class IndexArtifact:
    """Serialized, self-contained index for one payer. Consumed by the browser app."""

    payer_id: str
    payer_name: str
    disclaimer: str
    tokenizer_version: str
    k1: float
    b: float
    chunks: list[Chunk] = field(default_factory=list)
    postings: dict[str, list[Posting]] = field(default_factory=dict)
    chunk_lengths: list[int] = field(default_factory=list)

    @property
    def average_chunk_length(self) -> float:
        if not self.chunk_lengths:
            return 0.0
        return sum(self.chunk_lengths) / len(self.chunk_lengths)
