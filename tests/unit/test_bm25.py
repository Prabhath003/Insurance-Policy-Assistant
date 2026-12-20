from policy_assistant.index.bm25 import build_index, search
from policy_assistant.ingest.chunking import chunk_document


def _index(sample_document):
    chunks = chunk_document(sample_document)
    return build_index("test", "Test", "disc", chunks)


def test_relevant_chunk_ranks_first(sample_document) -> None:
    hits = search(_index(sample_document), "how many visits per year")
    assert hits[0].chunk.section_path[-1] == "Visit limits"


def test_empty_and_stopword_only_queries_return_nothing(sample_document) -> None:
    idx = _index(sample_document)
    assert search(idx, "") == []
    assert search(idx, "the and of") == []


def test_unknown_terms_return_nothing(sample_document) -> None:
    assert search(_index(sample_document), "xylophone quasar") == []


def test_top_k_limits_results(sample_document) -> None:
    hits = search(_index(sample_document), "coverage visits therapy maintenance", top_k=1)
    assert len(hits) == 1


def test_section_title_is_searchable(sample_document) -> None:
    hits = search(_index(sample_document), "exclusions")
    assert hits and hits[0].chunk.section_path[-1] == "Exclusions"


def test_invalid_top_k_rejected(sample_document) -> None:
    import pytest

    with pytest.raises(ValueError):
        search(_index(sample_document), "visits", top_k=0)
