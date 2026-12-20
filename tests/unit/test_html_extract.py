from policy_assistant.text.html_extract import extract_html

PAGE = """<html><head><title> Commercial   Policy </title><script>var x=1;</script></head>
<body><nav><p>Menu item</p></nav>
<h1>Physical Therapy</h1>
<p>Covered &amp; limited to
   24 visits.</p>
<ul><li>Documented baseline</li></ul>
<footer><p>Footer text</p></footer>
<h3>Exclusions</h3><p>Maintenance is excluded.</p>
</body></html>"""


def test_title_and_blocks_extracted_in_order() -> None:
    title, blocks = extract_html(PAGE)
    assert title == "Commercial Policy"
    assert [(b.kind, b.level, b.text) for b in blocks] == [
        ("heading", 1, "Physical Therapy"),
        ("paragraph", 0, "Covered & limited to 24 visits."),
        ("paragraph", 0, "Documented baseline"),
        ("heading", 3, "Exclusions"),
        ("paragraph", 0, "Maintenance is excluded."),
    ]


def test_navigation_and_scripts_are_skipped() -> None:
    _, blocks = extract_html(PAGE)
    texts = " ".join(b.text for b in blocks)
    assert "Menu item" not in texts and "Footer" not in texts and "var x" not in texts


def test_unclosed_tags_do_not_crash() -> None:
    _, blocks = extract_html("<p>one<p>two")
    assert [b.text for b in blocks] == ["one", "two"]
