# mistune-admonition

An admonition plugin for [mistune](https://mistune.lepture.com/) 3, analogous to the
[`admonition` extension](https://python-markdown.github.io/extensions/admonition/) of
Python-Markdown: same syntax and same HTML.

```
pip install mistune-admonition
```

Requires Python 3.11+ and mistune 3.2.1+.

## Usage

```python
import mistune

md = mistune.create_markdown(plugins=["mistune_admonition.admonition"])
print(
    md("""
!!! warning "Be *careful*"
    Some **text**.

    - A list
""")
)
```

```html
<div class="admonition warning">
<p class="admonition-title">Be <em>careful</em></p>
<p>Some <strong>text</strong>.</p>
<ul>
<li>A list</li>
</ul>
</div>
```

The package includes no CSS.

## Syntax

```markdown
!!! type extra-class "Optional title"
    Content, indented by 4 spaces.
```

- The type and any other classes are made of letters, digits, `_` and `-`. They are converted to
  lowercase.
- Without a title, the capitalized type is used: `!!! note` is titled "Note".
- An empty title, as in `!!! note ""`, omits the paragraph of the title.
- The content is any Markdown, including other admonitions. It ends at the first line which is not
  blank nor indented by 4 spaces.
- An admonition may be placed in a list item or in a block quote, and it may follow a paragraph
  without a blank line.

## Options

To set options, use the `AdmonitionPlugin` class:

```python
from mistune_admonition import AdmonitionPlugin

md = mistune.create_markdown(plugins=[AdmonitionPlugin(class_name="callout")])
```

| Option | Default | Description |
| --- | --- | --- |
| `class_name` | `"admonition"` | CSS class(es) of the `<div>`, before those in the document. |
| `title_class` | `"admonition-title"` | CSS class(es) of the title. |

## Extending

Subclass `AdmonitionPlugin` to override any step (`parse_classes`, `get_default_title`,
`extract_content`, `parse_content`, `build_token`...):

```python
class CustomTitles(AdmonitionPlugin):
    TITLES = {"note": "Please note", "warning": "Be careful"}

    def get_default_title(self, classes):
        return self.TITLES.get(classes[0]) or super().get_default_title(classes)
```

Or define `block_admonition` and `block_admonition_title` in your renderer to change the HTML:

```python
class MyRenderer(mistune.HTMLRenderer):
    def block_admonition(self, text, classes, class_name): ...

    def block_admonition_title(self, text, class_name): ...
```

With `renderer="ast"`, those are the types of the tokens. The content is parsed into child tokens,
so other plugins can process it. For example, its headings are included in the table of contents of
`mistune-toc`.

As with most plugins of mistune, there is no support for its Markdown and reStructuredText
renderers.

## Security

The title and the content are rendered by mistune, so HTML in them is escaped unless you use
`escape=False`. The classes are always escaped.

## Differences with Python-Markdown

In the admonitions themselves:

- In a list item, an admonition doesn't need a blank line before it. Python-Markdown leaves the
  following as text:

  ```markdown
  - item
      !!! note
          content
  ```

- In a list item, an admonition may also be indented by the width of the list marker, as is usual
  in CommonMark, and not only by 4 spaces:

  ```markdown
  - item

    !!! note
        content
  ```

- When a list item starts with an admonition, as in `- !!! note`, the content is always rendered as
  paragraphs. Python-Markdown makes no paragraph of the lines next to the marker if they are
  indented by 4 spaces, and makes a code block of them if they are indented by 8.
- Content separated from its admonition only by link reference definitions is not part of it:

  ```markdown
  !!! note
      content

  [link]: https://example.com

      a code block, but part of the admonition in Python-Markdown
  ```

- mistune limits the nesting of blocks, to 20 levels by default. Beyond that, `!!!` is left as text.

In their content, which is parsed with the rules of mistune, that is, those of CommonMark:

- Fenced code blocks work in an admonition. With the `fenced_code` extension of Python-Markdown they
  only work if they aren't indented.
- HTML blocks in an admonition aren't wrapped in a `<p>`.
- Lists of different types aren't merged, nor are block quotes separated by a blank line, and all of
  the items of a loose list have paragraphs.

mistune's own [admonition directive](https://mistune.lepture.com/en/latest/directives.html) is a
different feature, with its own syntax and HTML. Both can be used together.

## Development

```
uv run --group dev pytest
uv run --group dev ruff check .
uv run --group dev mypy
```

`tests/test_parity.py` compares the output with that of Python-Markdown. `tests/test_integration.py`
needs a checkout of `mistune-toc` next to this one, or the package installed, and is skipped otherwise.

## License

BSD-3-Clause. The syntax is derived from Python-Markdown; see [LICENSE](LICENSE).
