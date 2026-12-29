"""Use the plugin along with ``mistune-toc``."""

import markdown
import mistune
import pytest

mistune_toc = pytest.importorskip("mistune_toc")

TEXT = """\
[TOC]

# One

!!! note "Not a *heading*"
    ## Two

    !!! tip
        ### Three

- item

    !!! note
        ## Four

> !!! note
>     ## Two
"""


@pytest.mark.parametrize("reverse", [False, True])
def test_headings_in_toc(reverse):
    plugins = ["mistune_toc.toc", "mistune_admonition.admonition"]
    md = mistune.create_markdown(plugins=plugins[::-1] if reverse else plugins)
    html = md(TEXT)
    expected = markdown.Markdown(extensions=["toc", "admonition"])
    expected_html = expected.convert(TEXT)

    assert md.toc_tokens == expected.toc_tokens
    assert [token["name"] for token in md.toc_tokens[0]["children"]] == ["Two", "Four", "Two"]
    assert md.toc.strip() == expected.toc.strip()
    assert md.toc in html
    for heading in ('<h2 id="two">', '<h3 id="three">', '<h2 id="four">', '<h2 id="two_1">'):
        assert heading in html
        assert heading in expected_html


def test_marker_in_admonition():
    md = mistune.create_markdown(plugins=["mistune_toc.toc", "mistune_admonition.admonition"])
    html = md('!!! note "Contents"\n    [TOC]\n\n# One\n')
    assert '<p class="admonition-title">Contents</p>\n<div class="toc">' in html
