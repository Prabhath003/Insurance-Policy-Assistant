from __future__ import annotations

from pathlib import Path

import pytest

from policy_assistant.models import Block, Document

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_CORPUS = REPO_ROOT / "data" / "corpus" / "sample"


@pytest.fixture
def sample_document() -> Document:
    return Document(
        payer_id="test",
        policy_id="TEST-1",
        title="Physical Therapy",
        source_url="https://example.com/pt",
        blocks=(
            Block("heading", "Visit limits", 2),
            Block("paragraph", "Routine coverage allows 24 visits per year."),
            Block("heading", "Exclusions", 2),
            Block("paragraph", "Maintenance therapy is not covered."),
        ),
    )
