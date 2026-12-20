"""Guards the cross-language golden fixture: it must match what Python currently produces.

If this fails after an intentional change to tokenization or scoring, regenerate
tests/fixtures/bm25_golden.json, check the web suite still passes, and bump the versions.
"""

import json

from policy_assistant.index.bm25 import build_index, search
from policy_assistant.index.serialize import to_json_dict
from policy_assistant.pipeline import load_corpus
from tests.conftest import REPO_ROOT

FIXTURE = REPO_ROOT / "tests" / "fixtures" / "bm25_golden.json"


def test_golden_index_matches_current_builder() -> None:
    golden = json.loads(FIXTURE.read_text(encoding="utf-8"))
    chunks = load_corpus(REPO_ROOT / "data" / "corpus" / "sample", "sample")
    index = build_index("sample", "Sample", "SAMPLE DISCLAIMER", chunks)
    assert to_json_dict(index) == golden["index"]


def test_golden_rankings_match_current_search() -> None:
    golden = json.loads(FIXTURE.read_text(encoding="utf-8"))
    chunks = load_corpus(REPO_ROOT / "data" / "corpus" / "sample", "sample")
    index = build_index("sample", "Sample", "SAMPLE DISCLAIMER", chunks)
    for case in golden["queries"]:
        hits = search(index, case["query"], top_k=5)
        assert [h.chunk.id for h in hits] == [r["id"] for r in case["results"]], case["query"]
        for hit, expected in zip(hits, case["results"]):
            assert abs(hit.score - expected["score"]) < 1e-9
