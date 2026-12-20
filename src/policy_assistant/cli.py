"""Command-line interface: `python -m policy_assistant <command>`.

Commands:
  ingest       Crawl a payer's seed URLs into the Markdown corpus (network required).
  build        Build BM25 index JSON for every payer that has a corpus directory.
  ask          Ask one question against a payer's index (Gemini if GEMINI_API_KEY is set).
  validate     Check payer configs and corpus files without writing anything.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from policy_assistant import __version__
from policy_assistant.config import Settings
from policy_assistant.index.serialize import IndexFormatError, read_index
from policy_assistant.ingest.fetch import crawl, write_corpus
from policy_assistant.ingest.payers import (
    PayerConfig,
    PayerConfigError,
    discover_payers,
    load_payer,
)
from policy_assistant.llm.gemini import GeminiProvider
from policy_assistant.logging_utils import configure_logging
from policy_assistant.pipeline import build_payer_index, load_corpus
from policy_assistant.rag.answer import answer_question

EXIT_OK, EXIT_USAGE, EXIT_DATA = 0, 2, 3


def _payer(settings: Settings, payer_id: str) -> PayerConfig:
    return load_payer(Path(settings.payers_dir) / f"{payer_id}.json")


def cmd_ingest(args: argparse.Namespace, settings: Settings) -> int:
    payer = _payer(settings, args.payer)
    pages = crawl(payer)
    if not pages:
        print(f"No usable pages found for {payer.id}; corpus left unchanged.", file=sys.stderr)
        return EXIT_DATA
    out = Path(settings.corpus_dir) / payer.id
    written = write_corpus(pages, out)
    print(f"Wrote {len(written)} policy page(s) to {out}")
    return EXIT_OK


def cmd_build(args: argparse.Namespace, settings: Settings) -> int:
    payers = discover_payers(Path(settings.payers_dir))
    built = 0
    for payer in payers:
        if args.payer and payer.id != args.payer:
            continue
        corpus = Path(settings.corpus_dir) / payer.id
        if not corpus.is_dir():
            print(f"skip {payer.id}: no corpus at {corpus}", file=sys.stderr)
            continue
        count = build_payer_index(payer, corpus, Path(settings.index_dir) / f"{payer.id}.json")
        print(f"built {payer.id}: {count} chunks")
        built += 1
    if built == 0:
        print("nothing built", file=sys.stderr)
        return EXIT_DATA
    _write_manifest(Path(settings.index_dir), payers)
    return EXIT_OK


def _write_manifest(index_dir: Path, payers: list[PayerConfig]) -> None:
    """Write manifest.json listing only payers whose index file exists."""
    entries = [
        {"id": p.id, "name": p.name, "disclaimer": p.disclaimer, "index": f"{p.id}.json"}
        for p in payers
        if (index_dir / f"{p.id}.json").is_file()
    ]
    index_dir.mkdir(parents=True, exist_ok=True)
    (index_dir / "manifest.json").write_text(
        json.dumps({"schemaVersion": 1, "payers": entries}, indent=2), encoding="utf-8"
    )


def cmd_ask(args: argparse.Namespace, settings: Settings) -> int:
    index_path = Path(settings.index_dir) / f"{args.payer}.json"
    try:
        index = read_index(index_path)
    except IndexFormatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_DATA
    llm = None
    if settings.gemini_api_key and not args.no_llm:
        llm = GeminiProvider(settings.gemini_api_key, settings.gemini_model)
    result = answer_question(index, args.question, llm=llm)
    print(f"[{result.status.value}] {result.answer}")
    for c in result.citations:
        print(f"  [S{c.index}] {c.policy_id} — {c.section} ({c.source_url or 'no source URL'})")
    for w in result.warnings:
        print(f"  note: {w}")
    print(f"\n{result.disclaimer}")
    if llm is not None:
        llm.close()
    return EXIT_OK


def cmd_validate(args: argparse.Namespace, settings: Settings) -> int:
    problems = 0
    for payer in discover_payers(Path(settings.payers_dir)):
        corpus = Path(settings.corpus_dir) / payer.id
        if corpus.is_dir():
            try:
                chunks = load_corpus(corpus, payer.id)
                print(f"ok {payer.id}: {len(chunks)} chunks")
            except (ValueError, FileNotFoundError) as exc:
                problems += 1
                print(f"FAIL {payer.id}: {exc}", file=sys.stderr)
        else:
            print(f"ok {payer.id}: config valid (no corpus yet)")
    return EXIT_DATA if problems else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="policy_assistant",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--verbose", "-v", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ingest", help="crawl a payer's seed URLs into the corpus")
    p.add_argument("payer")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("build", help="build index JSON for payers with a corpus")
    p.add_argument("--payer", default=None)
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("ask", help="ask a question against one payer")
    p.add_argument("question")
    p.add_argument("--payer", default="sample")
    p.add_argument("--no-llm", action="store_true", help="never call the LLM")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("validate", help="validate payer configs and corpora")
    p.set_defaults(func=cmd_validate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging(verbose=args.verbose)
    settings = Settings.from_env()
    try:
        status: int = args.func(args, settings)
        return status
    except PayerConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_DATA
