import pytest

from policy_assistant.ingest.chunking import chunk_document
from policy_assistant.models import Block, Document


def test_chunks_respect_section_paths(sample_document) -> None:
    chunks = chunk_document(sample_document)
    assert [c.section_path for c in chunks] == [
        ("Physical Therapy", "Visit limits"),
        ("Physical Therapy", "Exclusions"),
    ]
    assert all(c.source_url == "https://example.com/pt" for c in chunks)


def test_nested_headings_build_full_path() -> None:
    doc = Document(
        "t",
        "P",
        "Title",
        "",
        (
            Block("heading", "A", 2),
            Block("heading", "B", 3),
            Block("paragraph", "text b"),
            Block("heading", "C", 2),
            Block("paragraph", "text c"),
        ),
    )
    paths = [c.section_path for c in chunk_document(doc)]
    assert paths == [("Title", "A", "B"), ("Title", "C")]


def test_long_paragraph_is_split_on_sentences_within_limit() -> None:
    sentence = "Coverage requires documentation of conservative care. "
    doc = Document("t", "P", "T", "", (Block("paragraph", sentence * 60),))
    chunks = chunk_document(doc, max_chars=300)
    assert len(chunks) > 1
    assert all(len(c.text) <= 300 for c in chunks)


def test_unbroken_token_is_hard_split() -> None:
    doc = Document("t", "P", "T", "", (Block("paragraph", "x" * 1000),))
    chunks = chunk_document(doc, max_chars=200)
    assert all(len(c.text) <= 200 for c in chunks)
    assert "".join(c.text for c in chunks) == "x" * 1000


def test_small_max_chars_rejected() -> None:
    with pytest.raises(ValueError):
        chunk_document(Document("t", "P", "T", "", ()), max_chars=10)
