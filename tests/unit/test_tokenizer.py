import json
from pathlib import Path

import pytest

from policy_assistant.text.tokenizer import TOKENIZER_VERSION, tokenize

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "tokenizer_cases.json"


def test_fixture_version_matches_tokenizer() -> None:
    assert json.loads(FIXTURE.read_text())["tokenizerVersion"] == TOKENIZER_VERSION


@pytest.mark.parametrize(
    "case", json.loads(FIXTURE.read_text())["cases"], ids=lambda c: c["input"][:30]
)
def test_golden_cases_match_contract(case: dict) -> None:
    assert tokenize(case["input"]) == case["tokens"]


def test_stopwords_and_single_chars_removed() -> None:
    assert tokenize("a the of x") == []
