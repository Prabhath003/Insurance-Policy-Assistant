"""Extract structural blocks (headings and paragraphs) from HTML using only the stdlib."""

from __future__ import annotations

from html.parser import HTMLParser

from policy_assistant.models import Block

_SKIP_TAGS = frozenset({"script", "style", "nav", "header", "footer", "aside", "form", "noscript"})
_HEADING_TAGS = {f"h{i}": i for i in range(1, 7)}
_TEXT_TAGS = frozenset({"p", "li", "td", "th", "blockquote", "pre", "dt", "dd"})


def _normalize(text: str) -> str:
    return " ".join(text.split())


class _BlockParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self.title: str = ""
        self._skip_depth = 0
        self._in_title = False
        self._current_tag: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "title":
            self._in_title = True
        if tag in _HEADING_TAGS or tag in _TEXT_TAGS:
            self._flush()
            self._current_tag = tag

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if tag == "title":
            self._in_title = False
        if tag == self._current_tag:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
            return
        if self._skip_depth or self._current_tag is None:
            return
        self._buffer.append(data)

    def _flush(self) -> None:
        text = _normalize("".join(self._buffer))
        tag = self._current_tag
        self._buffer = []
        self._current_tag = None
        if not text or tag is None:
            return
        if tag in _HEADING_TAGS:
            self.blocks.append(Block(kind="heading", text=text, level=_HEADING_TAGS[tag]))
        else:
            self.blocks.append(Block(kind="paragraph", text=text))

    def close(self) -> None:
        self._flush()
        super().close()


def extract_html(html: str) -> tuple[str, list[Block]]:
    """Return (page title, ordered blocks) for an HTML document."""
    parser = _BlockParser()
    parser.feed(html)
    parser.close()
    return _normalize(parser.title), parser.blocks
