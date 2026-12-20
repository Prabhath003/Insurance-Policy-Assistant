import json

import pytest

from policy_assistant.index.bm25 import build_index, search
from policy_assistant.index.serialize import IndexFormatError, read_index, write_index
from policy_assistant.ingest.chunking import chunk_document


def test_round_trip_preserves_search_results(tmp_path, sample_document) -> None:
    original = build_index("test", "Test", "disc", chunk_document(sample_document))
    path = tmp_path / "test.json"
    write_index(original, path)
    loaded = read_index(path)
    q = "maintenance therapy"
    assert [h.chunk.id for h in search(loaded, q)] == [h.chunk.id for h in search(original, q)]
    assert [h.score for h in search(loaded, q)] == [h.score for h in search(original, q)]


def test_unsupported_schema_rejected(tmp_path) -> None:
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"schemaVersion": 99}))
    with pytest.raises(IndexFormatError, match="unsupported schemaVersion"):
        read_index(path)


def test_malformed_index_rejected(tmp_path) -> None:
    path = tmp_path / "broken.json"
    path.write_text(json.dumps({"schemaVersion": 1, "payerId": "x"}))
    with pytest.raises(IndexFormatError, match="malformed"):
        read_index(path)


def test_invalid_json_rejected(tmp_path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{not json")
    with pytest.raises(IndexFormatError, match="cannot read"):
        read_index(path)
