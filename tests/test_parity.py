"""Compare the output with the one of the ``admonition`` extension of Python-Markdown."""

import random
import re
from html.parser import HTMLParser

import markdown
import mistune
import pytest

DOCUMENTS = {
    # First line
    "basic": '!!! warning "Be *careful*"\n    Some **text**.\n',
    "default title": "!!! note\n    a\n",
    "empty title": '!!! note ""\n    a\n',
    "blank title": '!!! note " "\n    a\n',
    "no content": "!!! note\n",
    "no content nor newline": "!!! note",
    "many classes": "!!! Danger   High-light _x\n    a\n",
    "classes and title": '!!! danger highlight "Title"\n    a\n',
    "no space": "!!!note\n    a\n",
    "trailing spaces": '!!! note   "Title"   \n    a\n',
    "not ascii": '!!! Straße\n    a\n\n!!! 注意 "标题"\n    a\n',
    "markup in type": "!!! __note__\n    a\n",
    "markup in title": '!!! note "*a* `<b>` [c](/d) & \\* &amp; &lt;"\n    a\n',
    "quotes in title": '!!! note "a "b" c"\n    a\n',
    "tabs": '!!!\tnote\t"Title"\n\ta\n\n\t\tcode\n',
    "crlf": "!!! note\r\n    a\r\n\r\n    b\r\n",
    # Not an admonition
    "no type": "!!!\n    a\n",
    "two spaces": "!!!  note\n    a\n",
    "four marks": "!!!! note\n    a\n",
    "invalid type": "!!! a.b\n    a\n",
    "single quotes": "!!! note 'Title'\n    a\n",
    "unclosed title": '!!! note "Title\n    a\n',
    "text after title": '!!! note "Title" b\n    a\n',
    "no space before title": '!!! note"Title"\n    a\n',
    "marks in text": "a !!! note\n    b\n",
    "indented marks": " !!! note\n    a\n\n   !!! note\n    a\n",
    "indented continuation": "a\n    !!! note\n        b\n",
    "in code block": "    !!! note\n        a\n",
    "in html block": "<div>\n!!! note\n    a\n</div>\n",
    # Extent
    "many paragraphs": "!!! note\n    a\n    b\n\n    c\n\n\n\n    d\n\ne\n",
    "blank line first": "!!! note\n\n    a\n\nb\n",
    "lines with spaces": "!!! note\n    a\n  \n    b\n        \n    c\n",
    "not indented": "!!! note\na\n",
    "less indented": "!!! note\n   a\n",
    "more indented": "!!! note\n      a\n\n        b\n",
    "no lazy continuation": "!!! note\n    a\nb\n",
    "after a paragraph": "a\n!!! note\n    b\n",
    "after a heading": "# A\n!!! note\n    b\n# C\n",
    "after a list": "- a\n!!! note\n    b\n",
    "after a list and a blank line": "- a\n\n!!! note\n    b\n",
    "after a nested list": "- a\n    - b\n!!! note\n    c\n",
    "after a quote": "> a\n!!! note\n    b\n",
    "after nested quotes": "> > a\n!!! note\n    b\n",
    "before a rule": "!!! note\n    a\n---\n",
    "consecutive": '!!! a\n!!! b\n    x\n!!! c ""\n    y\n\n!!! d\n',
    # Content
    "headings": "!!! note\n    # A\n\n    ## B\n    b\n\n    C\n    ---\n",
    "code": "!!! note\n    a\n\n        <code>\n\n          !!! note\n              b\n\n    c\n",
    "code only": "!!! note\n        code\n",
    "tight list": "!!! note\n    - a\n    - b\n        - c\n",
    "loose list": "!!! note\n    a\n\n    1.  b\n\n    2.  c\n\n        d\n\n            code\n\n    e\n",
    "quote": "!!! note\n    > a\n    > b\n\n    c\n",
    "raw html": "!!! note\n    a <b>b</b>\n\n    <i>c</i>\n",
    "reference links": "!!! note\n    [a], [b]\n\n    [a]: /a\n\n[a]\n\n[b]: /b\n",
    # Nesting
    "nested": '!!! a\n    x\n\n    !!! b ""\n        y\n\n        !!! c "C"\n            z\n\n    w\n\nv\n',
    "nested first": "!!! a\n    !!! b\n        x\n    y\n",
    "in list item": "- a\n\n    !!! note\n        b\n\n        c\n\n            code\n\n    d\n\n- e\n",
    "in ordered list item": "1. a\n\n    !!! note\n        b\n\n            code\n\n    c\n",
    "in nested list": "- a\n\n    - b\n\n        !!! note\n            c\n\n            - d\n\n"
    "                !!! tip\n                    e\n\n    f\n",
    "in quote": "> a\n>\n> !!! note\n>     b\n>\n>     c\n>\n> d\n",
    "in quote first": "> !!! note\n>     a\n> b\n",
    "in quote, less indented": "> !!! note\n>   a\n",
    "in list in quote": "> - a\n>\n>     !!! note\n>         b\n",
    "list in admonition in list": "- a\n\n    !!! note\n        - b\n        - c\n\n    d\n",
    "quote in admonition in quote": "> !!! note\n>     > a\n>\n>     b\n",
    # Python-Markdown makes no paragraph of the first lines of this one
    "in list item first": "- !!! note\n    # a\n\n        b\n\n            code\n\n    c\n",
}


def normalize(text):
    """Remove the differences between both parsers which are unrelated to admonitions."""
    text = text.replace("&quot;", '"').replace("\n</code>", "</code>").replace("<hr />", "<hr>")
    text = re.sub(r"\s*(</?(?:p|div|li|ul|ol|blockquote|h\d|pre|hr)\b[^>]*>)\s*", r"\1", text)
    # Python-Markdown keeps the indentation of the lines of a paragraph
    parts = re.split(r"(<pre>.*?</pre>)", text, flags=re.S)
    return "".join(p if p.startswith("<pre>") else re.sub(r"\n +", "\n", p) for p in parts).strip()


def convert_both(text):
    result = mistune.create_markdown(escape=False, plugins=["mistune_admonition.admonition"])(text)
    return result, markdown.markdown(text, extensions=["admonition"])


@pytest.mark.parametrize("name", DOCUMENTS)
def test_same_output(name):
    result, expected = convert_both(DOCUMENTS[name])
    assert normalize(result) == normalize(expected)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_same_output_after_other_content(name):
    result, expected = convert_both("# Title\n\ntext\n\n" + DOCUMENTS[name] + "\n\nthe end\n")
    assert normalize(result) == normalize(expected)


class WordParser(HTMLParser):
    """Find the admonitions in which every word is."""

    def __init__(self, html):
        super().__init__()
        self.stack = []
        self.words = {}
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.stack.append(dict(attrs).get("class") if tag == "div" else None)

    def handle_endtag(self, tag):
        self.stack.pop()

    def handle_data(self, data):
        for word in re.findall(r"\bw\d+", data):
            assert word not in self.words
            self.words[word] = [name for name in self.stack if name]


@pytest.mark.parametrize("prefix", ["", "> "])
def test_same_structure_of_random_documents(prefix):
    rng = random.Random(0)
    line_types = ["", "", "!!! n{}", "!!! n{}", "w{}", "w{}", "w{}", "# w{}", "> w{}"]
    for _ in range(1500):
        lines = [
            " " * rng.choice([0, 0, 4, 4, 8, 12]) + rng.choice(line_types).format(i) for i in range(rng.randint(2, 9))
        ]
        text = "".join(prefix + line + "\n" for line in lines)
        result, expected = convert_both(text)
        assert WordParser(result).words == WordParser(expected).words, text
