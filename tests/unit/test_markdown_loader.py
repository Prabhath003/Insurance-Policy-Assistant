import pytest

from policy_assistant.text.markdown_loader import PolicyFormatError, load_markdown_document


def test_loads_metadata_sections_and_paragraphs(tmp_path) -> None:
    f = tmp_path / "pt.md"
    f.write_text(
        "# Physical Therapy\nPolicy ID: PT-9\nSource: https://example.com/x\n\n"
        "## Limits\nLine one\nline two\n\n- bullet item\n\n### Sub\nBody.\n",
        encoding="utf-8",
    )
    doc = load_markdown_document(f, payer_id="uhc")
    assert doc.title == "Physical Therapy"
    assert doc.policy_id == "PT-9"
    assert doc.source_url == "https://example.com/x"
    assert [b.kind for b in doc.blocks] == [
        "heading",
        "paragraph",
        "paragraph",
        "heading",
        "paragraph",
    ]
    assert doc.blocks[1].text == "Line one line two"


def test_policy_id_defaults_to_filename(tmp_path) -> None:
    f = tmp_path / "mri-spine.md"
    f.write_text("# MRI\n\nBody text.\n", encoding="utf-8")
    assert load_markdown_document(f, "x").policy_id == "MRI-SPINE"


def test_missing_title_is_rejected(tmp_path) -> None:
    f = tmp_path / "bad.md"
    f.write_text("## Only a section\n\nText\n", encoding="utf-8")
    with pytest.raises(PolicyFormatError, match="missing top-level"):
        load_markdown_document(f, "x")


def test_empty_body_is_rejected(tmp_path) -> None:
    f = tmp_path / "empty.md"
    f.write_text("# Title only\n", encoding="utf-8")
    with pytest.raises(PolicyFormatError, match="no body text"):
        load_markdown_document(f, "x")
