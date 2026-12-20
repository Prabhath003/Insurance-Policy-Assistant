import json

from policy_assistant.cli import main
from tests.conftest import REPO_ROOT


def _env(monkeypatch, tmp_path):
    monkeypatch.setenv("PAYERS_DIR", str(REPO_ROOT / "payers"))
    monkeypatch.setenv("CORPUS_DIR", str(REPO_ROOT / "data" / "corpus"))
    monkeypatch.setenv("INDEX_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_build_then_ask_end_to_end(monkeypatch, tmp_path, capsys) -> None:
    _env(monkeypatch, tmp_path)
    assert main(["build", "--payer", "sample"]) == 0
    manifest = json.loads((tmp_path / "data" / "manifest.json").read_text())
    assert [p["id"] for p in manifest["payers"]] == ["sample"]

    assert main(["ask", "how many physical therapy visits per year", "--payer", "sample"]) == 0
    out = capsys.readouterr().out
    assert "[extractive]" in out and "24 visits" in out
    assert "SAMPLE DATA" in out


def test_ask_without_index_returns_data_error(monkeypatch, tmp_path, capsys) -> None:
    _env(monkeypatch, tmp_path)
    assert main(["ask", "anything", "--payer", "nope"]) == 3
    assert "cannot read index" in capsys.readouterr().err


def test_validate_reports_uhc_config_without_corpus(monkeypatch, tmp_path, capsys) -> None:
    _env(monkeypatch, tmp_path)
    assert main(["validate"]) == 0
    out = capsys.readouterr().out
    assert "ok uhc: config valid" in out and "ok sample" in out
