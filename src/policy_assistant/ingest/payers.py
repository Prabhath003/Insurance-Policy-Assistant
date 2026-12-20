"""Payer configuration: the only place a new insurer is declared (see docs/adding-a-payer.md)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


class PayerConfigError(ValueError):
    pass


@dataclass(frozen=True)
class PayerConfig:
    id: str
    name: str
    disclaimer: str
    seeds: tuple[str, ...] = ()
    allowed_prefixes: tuple[str, ...] = ()
    max_pages: int = 50
    request_delay_seconds: float = 1.0
    extra: dict[str, str] = field(default_factory=dict)


def load_payer(path: Path) -> PayerConfig:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PayerConfigError(f"cannot read payer config {path}: {exc}") from exc
    for key in ("id", "name", "disclaimer"):
        if not raw.get(key):
            raise PayerConfigError(f"{path}: missing required field '{key}'")
    payer_id = raw["id"]
    if not payer_id.replace("-", "").isalnum() or payer_id != payer_id.lower():
        raise PayerConfigError(f"{path}: id must be lowercase alphanumeric with dashes")
    seeds = tuple(raw.get("seeds", []))
    for url in seeds:
        if not url.startswith("https://"):
            raise PayerConfigError(f"{path}: seed URLs must use https: {url}")
    max_pages = int(raw.get("max_pages", 50))
    if max_pages < 1:
        raise PayerConfigError(f"{path}: max_pages must be >= 1")
    return PayerConfig(
        id=payer_id,
        name=raw["name"],
        disclaimer=raw["disclaimer"],
        seeds=seeds,
        allowed_prefixes=tuple(raw.get("allowed_prefixes", [])),
        max_pages=max_pages,
        request_delay_seconds=float(raw.get("request_delay_seconds", 1.0)),
    )


def discover_payers(directory: Path) -> list[PayerConfig]:
    return [load_payer(p) for p in sorted(directory.glob("*.json"))]
