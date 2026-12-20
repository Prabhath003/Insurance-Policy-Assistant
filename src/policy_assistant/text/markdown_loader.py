"""Load hand-authored policy documents written in a small Markdown subset.

Format:
    # Policy title                       <- required, first H1 is the title
    Policy ID: SAMPLE-001                  <- optional metadata lines before the body
    Source: https://example.org/policy     <- optional
    ## Section heading                    <- H2-H6 become section headings
    Paragraph text separated by blank lines. Bullet lines starting with "- " are paragraphs.
"""

from __future__ import annotations

import re
from pathlib import Path

from policy_assistant.models import Block, Document

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_META_RE = re.compile(r"^(Policy ID|Source):\s*(.+?)\s*$")


class PolicyFormatError(ValueError):
    """Raised when a source document does not follow the expected format."""


def load_markdown_document(path: Path, payer_id: str) -> Document:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = ""
    policy_id = path.stem.upper()
    source_url = ""
    blocks: list[Block] = []
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            text = " ".join(part.strip() for part in paragraph).strip()
            if text:
                blocks.append(Block(kind="paragraph", text=text))
            paragraph.clear()

    for raw in lines:
        line = raw.rstrip()
        heading = _HEADING_RE.match(line)
        meta = _META_RE.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            text = heading.group(2)
            if level == 1 and not title:
                title = text
            else:
                blocks.append(Block(kind="heading", text=text, level=level))
        elif meta and not blocks and not paragraph:
            key, value = meta.group(1), meta.group(2)
            if key == "Policy ID":
                policy_id = value
            else:
                source_url = value
        elif not line.strip():
            flush()
        else:
            paragraph.append(line)
    flush()

    if not title:
        raise PolicyFormatError(f"{path}: missing top-level '# Title' heading")
    if not any(b.kind == "paragraph" for b in blocks):
        raise PolicyFormatError(f"{path}: document has no body text")
    return Document(
        payer_id=payer_id,
        policy_id=policy_id,
        title=title,
        source_url=source_url,
        blocks=tuple(blocks),
    )
