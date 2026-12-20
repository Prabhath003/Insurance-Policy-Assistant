import httpx
import pytest

from policy_assistant.ingest.fetch import crawl, slugify, write_corpus
from policy_assistant.ingest.payers import PayerConfig, PayerConfigError, load_payer

ROBOTS_ALLOW = "User-agent: *\nAllow: /\n"


def _payer(**kw) -> PayerConfig:
    base = dict(
        id="demo",
        name="Demo",
        disclaimer="d",
        seeds=("https://site.test/policies/a.html",),
        allowed_prefixes=("/policies/",),
        max_pages=10,
        request_delay_seconds=0.0,
    )
    base.update(kw)
    return PayerConfig(**base)


def _site():
    pages = {
        "/policies/a.html": '<title>A</title><h1>A</h1><p>Alpha text.</p><a href="b.html">b</a>'
        '<a href="/other/x.html">out</a>',
        "/policies/b.html": "<title>B</title><p>Beta text.</p>",
        "/other/x.html": "<p>Outside prefix</p>",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS_ALLOW)
        if path in pages:
            return httpx.Response(200, text=pages[path], headers={"content-type": "text/html"})
        return httpx.Response(404)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_crawl_stays_within_prefix_and_collects_pages() -> None:
    pages = crawl(
        _payer(seeds=("https://site.test/policies/a.html",)), client=_site(), sleep=lambda s: None
    )
    urls = sorted(p.url for p in pages)
    assert urls == ["https://site.test/policies/a.html", "https://site.test/policies/b.html"]


def test_robots_disallow_is_respected() -> None:
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /policies/\n")
        return httpx.Response(200, text="<p>x</p>", headers={"content-type": "text/html"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert crawl(_payer(), client=client, sleep=lambda s: None) == []


def test_unreadable_robots_fails_closed() -> None:
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(500)
        return httpx.Response(200, text="<p>x</p>", headers={"content-type": "text/html"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert crawl(_payer(), client=client, sleep=lambda s: None) == []


def test_max_pages_cap_is_enforced() -> None:
    pages = crawl(_payer(max_pages=1), client=_site(), sleep=lambda s: None)
    assert len(pages) == 1


def test_write_corpus_produces_loadable_markdown(tmp_path) -> None:
    from policy_assistant.text.markdown_loader import load_markdown_document

    pages = crawl(_payer(), client=_site(), sleep=lambda s: None)
    written = write_corpus(pages, tmp_path)
    doc = load_markdown_document(written[0], payer_id="demo")
    assert doc.source_url.startswith("https://site.test/")
    assert doc.blocks


def test_slugify() -> None:
    assert slugify("Physical Therapy: Outpatient!") == "physical-therapy-outpatient"
    assert slugify("!!!") == "policy"


def test_payer_config_validation(tmp_path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text('{"id": "UHC", "name": "x", "disclaimer": "d"}')
    with pytest.raises(PayerConfigError, match="lowercase"):
        load_payer(bad)
    http_seed = tmp_path / "http.json"
    http_seed.write_text('{"id": "ok", "name": "x", "disclaimer": "d", "seeds": ["http://a.test"]}')
    with pytest.raises(PayerConfigError, match="https"):
        load_payer(http_seed)
    missing = tmp_path / "missing.json"
    missing.write_text('{"id": "ok", "name": "x"}')
    with pytest.raises(PayerConfigError, match="disclaimer"):
        load_payer(missing)
