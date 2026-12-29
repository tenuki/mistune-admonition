import mistune
import pytest
from mistune.directives import Admonition, RSTDirective

from mistune_admonition import AdmonitionPlugin, admonition

TEXT = '!!! warning "Be *careful*"\n    Some **text**.\n'
HTML = """\
<div class="admonition warning">
<p class="admonition-title">Be <em>careful</em></p>
<p>Some <strong>text</strong>.</p>
</div>
"""


def create(*plugins, **kwargs):
    return mistune.create_markdown(plugins=plugins or [admonition], **kwargs)


def box(content, name="note", title="Note"):
    return f'<div class="admonition {name}">\n<p class="admonition-title">{title}</p>\n{content}</div>\n'


@pytest.mark.parametrize("plugin", [admonition, AdmonitionPlugin(), "mistune_admonition.admonition"])
def test_plugin(plugin):
    assert create(plugin)(TEXT) == HTML


def test_shared_instance():
    plugin = AdmonitionPlugin()
    assert create(plugin)(TEXT) == create(plugin)(TEXT) == HTML


def test_class_names():
    md = create(AdmonitionPlugin(class_name="callout box", title_class="title"))
    assert md("!!! note\n    a\n") == '<div class="callout box note">\n<p class="title">Note</p>\n<p>a</p>\n</div>\n'


def test_subclass():
    class MyPlugin(AdmonitionPlugin):
        TITLES = {"note": "Please note"}

        def parse_classes(self, text):
            return ["x-" + name for name in super().parse_classes(text)]

        def get_default_title(self, classes):
            return self.TITLES[classes[0][2:]]

    assert create(MyPlugin())("!!! note\n    a\n") == box("<p>a</p>\n", "x-note", "Please note")


def test_custom_renderer():
    class MyRenderer(mistune.HTMLRenderer):
        def block_admonition(self, text, classes, class_name):
            return f"<aside>{classes}{text}</aside>"

        def block_admonition_title(self, text, class_name):
            return f"<b>{text}</b>"

    assert create(renderer=MyRenderer())("!!! a b\n    x\n") == "<aside>['a', 'b']<b>A</b><p>x</p>\n</aside>"


def test_ast():
    assert create(renderer=None)('!!! note tip "*T*"\n    # H\n') == [
        {
            "type": "block_admonition",
            "attrs": {"classes": ["note", "tip"], "class_name": "admonition"},
            "children": [
                {
                    "type": "block_admonition_title",
                    "attrs": {"class_name": "admonition-title"},
                    "children": [{"type": "emphasis", "children": [{"type": "text", "raw": "T"}]}],
                },
                {
                    "type": "heading",
                    "attrs": {"level": 1},
                    "style": "atx",
                    "children": [{"type": "text", "raw": "H"}],
                },
            ],
        }
    ]


@pytest.mark.parametrize(
    "title, expected",
    [
        ("<script>x</script>", "&lt;script&gt;x&lt;/script&gt;"),
        ('" onclick="x', "&quot; onclick=&quot;x"),
        ("[a](javascript:x)", '<a href="#harmful-link">a</a>'),
        ("</p></div>", "&lt;/p&gt;&lt;/div&gt;"),
    ],
)
def test_escaped_title(title, expected):
    assert create()(f'!!! note "{title}"\n    a\n') == box("<p>a</p>\n", title=expected)


@pytest.mark.parametrize("name", ['a"onclick="x', "a'b", "<b>", "a>", "a&quot;", "a/b", "a=b"])
def test_invalid_class(name):
    assert "<div" not in create()(f"!!! {name}\n    a\n")
    assert "<div" not in create()(f'!!! note {name} "Title"\n    a\n')


def test_classes_are_escaped_in_any_case():
    class MyPlugin(AdmonitionPlugin):
        def parse_classes(self, text):
            return ['"><script>']

    assert '<div class="admonition &quot;&gt;&lt;script&gt;">' in create(MyPlugin())("!!! note\n    a\n")


def test_escaped_content():
    assert create()("!!! note\n    <script>x</script>\n") == box("<p>&lt;script&gt;x&lt;/script&gt;</p>\n")


@pytest.mark.parametrize(
    "text",
    [
        # Relative to the text of the item, as in CommonMark
        "- !!! note\n      a\n\n          code\n",
        "1. !!! note\n       a\n\n           code\n",
        "- !!! note\n        a\n\n            code\n",
        # By 4 spaces, as in Python-Markdown
        "- !!! note\n    a\n\n        b\n\n            code\n",
        "1. !!! note\n    a\n\n        b\n\n            code\n",
    ],
)
def test_first_in_list_item(text):
    b = "<p>b</p>\n" if " b\n" in text else ""
    content = f"<p>a</p>\n{b}<pre><code>code</code></pre>\n"
    assert box(content) in create()(text)


@pytest.mark.parametrize("marker", ["- ", "-  ", "-   ", "1. ", "10. "])
@pytest.mark.parametrize("indent", [None, 4])
def test_indentation_in_list_item(marker, indent):
    """Both the indentation of CommonMark and the one of Python-Markdown."""
    lines = ["!!! note", "    b", "", "        code", "", "c"]
    indentation = " " * (indent or len(marker))
    text = marker + "a\n\n" + "".join(indentation + line + "\n" for line in lines)
    assert box("<p>b</p>\n<pre><code>code</code></pre>\n") + "<p>c</p>" in create()(text)


def test_in_tight_list():
    assert create()("- a\n    !!! note\n        b\n- c\n").count("<div") == 1


def test_fenced_code():
    md = create()
    assert md("```\n!!! note\n    a\n```\n") == "<pre><code>!!! note\n    a\n</code></pre>\n"
    code = "<pre><code>!!! note\n    a\n\nb\n</code></pre>\n"
    assert md("!!! note\n    ```\n    !!! note\n        a\n\n    b\n    ```\n") == box(code)
    assert md("- a\n\n    ```\n    !!! note\n        a\n    ```\n").count("<div") == 0


@pytest.mark.parametrize("prefix", ["- ", "> "])
def test_html_block_still_interrupts(prefix):
    text = prefix + "a\n<div>\nb\n</div>\n"
    assert create()(text) == mistune.create_markdown()(text)


def test_other_plugins():
    md = create("table", "footnotes", "def_list", "speedup", admonition)
    html = md("!!! note\n    | a | b |\n    |---|---|\n    | c | d[^1] |\n\n[^1]: x\n")
    assert "<table>" in html
    assert 'id="fn-1"' in html
    assert box("<p>c</p>\n") in md("a\n:   b\n\n    !!! note\n        c\n")


def test_mistune_directive():
    md = create(admonition, RSTDirective([Admonition()]))
    html = md(".. note:: A\n\n   a\n\n" + TEXT)
    assert html.startswith('<section class="admonition note">')
    assert html.endswith(HTML)


@pytest.mark.parametrize("step", ["    ", "    > ", "    - "])
def test_nesting_limit(step):
    text = "".join(step * i + "!!! note\n" for i in range(150)) + step * 150 + "a\n"
    html = create()(text)
    assert 0 < html.count("<div") <= 20
    assert html.count("<div") == html.count("</div")


def test_large_documents():
    md = create()
    assert md("!!! a\n    x\n\n" * 5000).count("<div") == 5000
    assert md("- x\n!!! a\n" * 5000).count("<div") == 5000
    assert md("!!! a" + " a" * 50000 + " !\n").count("<div") == 0
    assert md('!!! a "' + ' "' * 50000 + "!\n").count("<div") == 0
    # mistune 3.2.1 itself is quadratic for this one
    assert md("!!! a" + " " * 5000 + "!\n").count("<div") == 0
