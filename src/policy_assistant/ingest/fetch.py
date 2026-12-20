"""Polite, bounded crawler for payer policy pages.

Guarantees: robots.txt is honoured, requests are rate-limited, the crawl stays on the
seed origin and allowed path prefixes, and the page count is capped. Pages are converted
to the Markdown corpus format so the build step has a single input.
"""

from __future__ import annotations

import logging
import re
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib import robotparser
from urllib.parse import urldefrag, urljoin, urlparse

import httpx

from policy_assistant.ingest.payers import PayerConfig
from policy_assistant.models import Block
from policy_assistant.text.html_extract import extract_html

USER_AGENT = (
    "InsurancePolicyAssistantBot/1.0 (+https://github.com/Prabhath003/Insurance-Policy-Assistant)"
)
MAX_BYTES = 5 * 1024 * 1024
_HREF_RE = re.compile(r"""href\s*=\s*["']([^"'#]+)["']""", re.IGNORECASE)

log = logging.getLogger(__name__)
_DISALLOW_ALL = ["User-agent: *", "Disallow: /"]
_ALLOW_ALL = ["User-agent: *", "Allow: /"]


@dataclass(frozen=True)
class FetchedPage:
    url: str
    title: str
    blocks: tuple[Block, ...]


def _allowed(url: str, payer: PayerConfig, origins: set[str]) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https" or f"{parsed.scheme}://{parsed.netloc}" not in origins:
        return False
    if not payer.allowed_prefixes:
        return True
    return any(parsed.path.startswith(prefix) for prefix in payer.allowed_prefixes)


def _robots_for(client: httpx.Client, origin: str) -> robotparser.RobotFileParser:
    rp = robotparser.RobotFileParser()
    try:
        response = client.get(f"{origin}/robots.txt")
        if response.status_code in (401, 403) or response.status_code >= 500:
            rp.parse(_DISALLOW_ALL)  # RFC 9309: unreachable/forbidden robots => fail closed
        elif response.status_code >= 400:
            rp.parse(_ALLOW_ALL)  # RFC 9309: other 4xx => no robots restrictions
        else:
            rp.parse(response.text.splitlines())
    except httpx.HTTPError:
        rp.parse(_DISALLOW_ALL)  # network failure => fail closed
    return rp


def crawl(
    payer: PayerConfig,
    client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> list[FetchedPage]:
    own_client = client is None
    client = client or httpx.Client(
        headers={"User-Agent": USER_AGENT}, timeout=30.0, follow_redirects=True
    )
    origins = {f"{urlparse(s).scheme}://{urlparse(s).netloc}" for s in payer.seeds}
    robots = {o: _robots_for(client, o) for o in origins}

    queue: deque[str] = deque(payer.seeds)
    seen: set[str] = set()
    pages: list[FetchedPage] = []
    try:
        while queue and len(pages) < payer.max_pages:
            url, _ = urldefrag(queue.popleft())
            if url in seen or not _allowed(url, payer, origins):
                continue
            seen.add(url)
            origin = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            if not robots[origin].can_fetch(USER_AGENT, url):
                log.info("robots.txt disallows %s", url)
                continue
            try:
                response = client.get(url)
            except httpx.HTTPError as exc:
                log.warning("fetch failed for %s: %s", url, exc)
                continue
            if response.status_code != 200 or len(response.content) > MAX_BYTES:
                log.info("skipping %s (status %s)", url, response.status_code)
                continue
            if "html" not in response.headers.get("content-type", ""):
                continue
            title, blocks = extract_html(response.text)
            if any(b.kind == "paragraph" for b in blocks):
                pages.append(FetchedPage(url=url, title=title or url, blocks=tuple(blocks)))
            for href in _HREF_RE.findall(response.text):
                absolute = urldefrag(urljoin(url, href))[0]
                if absolute not in seen:
                    queue.append(absolute)
            sleep(payer.request_delay_seconds)
    finally:
        if own_client:
            client.close()
    return pages


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:80] or "policy"


def write_corpus(pages: list[FetchedPage], out_dir: Path) -> list[Path]:
    """Write one reviewable Markdown file per page in the corpus format."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for n, page in enumerate(pages, start=1):
        lines = [
            f"# {page.title}",
            f"Policy ID: {_policy_id(page.url, n)}",
            f"Source: {page.url}",
            "",
        ]
        for block in page.blocks:
            if block.kind == "heading":
                lines += [f"{'#' * max(2, block.level)} {block.text}", ""]
            else:
                lines += [block.text, ""]
        path = out_dir / f"{slugify(page.title)}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        written.append(path)
    return written


def _policy_id(url: str, n: int) -> str:
    tail = slugify(urlparse(url).path.rsplit("/", 1)[-1].rsplit(".", 1)[0])
    return (tail or f"page-{n}").upper()
