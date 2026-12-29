"""The ``admonition`` plugin. Its syntax is derived from Python-Markdown. See LICENSE
for its copyright notice."""

import re
from typing import TYPE_CHECKING, Any, Dict, List, Match, Optional, Tuple

from .renderers import render_block_admonition, render_block_admonition_title

if TYPE_CHECKING:
    from mistune.block_parser import BlockParser
    from mistune.core import BlockState
    from mistune.markdown import Markdown

__all__ = ["AdmonitionPlugin", "admonition"]

_TAB_LENGTH = 4


class AdmonitionPlugin:
    """A configurable admonition plugin::

        import mistune
        from mistune_admonition import AdmonitionPlugin

        md = mistune.create_markdown(plugins=[AdmonitionPlugin(class_name="callout")])

    The content of an admonition is parsed into child tokens, so other plugins can
    see, for example, the headings in it.

    An instance holds no document state, so it may be shared by many ``Markdown``
    instances.

    :param class_name: CSS class(es) of every admonition, before those in the document
    :param title_class: CSS class(es) of the titles
    """

    #: Name of the block rule
    RULE = "admonition"

    #: Name of the block rule for the contents of list items
    LIST_RULE = "admonition_in_list"

    #: The first line of an admonition. It must have no named groups.
    PATTERN = r'^( {0,3})!!![ \t]?([\w\-]+(?:[ \t]+[\w\-]+)*)(?:[ \t]+"(.*?)")?[ \t]*$'

    def __init__(self, *, class_name: str = "admonition", title_class: str = "admonition-title") -> None:
        self.class_name = class_name
        self.title_class = title_class
        self._first_line_re = re.compile(self.PATTERN, re.M)

    def __call__(self, md: "Markdown") -> None:
        self.register_rules(md.block)
        self.interrupt_containers(md.block)
        if md.renderer and md.renderer.NAME == "html":
            md.renderer.register("block_admonition", render_block_admonition)
            md.renderer.register("block_admonition_title", render_block_admonition_title)

    def register_rules(self, block: "BlockParser") -> None:
        """Register the rules for the document, block quotes and list items."""
        block.register(self.RULE, self.PATTERN, self.parse_admonition, before="list")
        block.insert_rule(block.block_quote_rules, self.RULE, before="list")
        block.register(self.LIST_RULE, self.PATTERN, self.parse_admonition_in_list)
        block.rules.remove(self.LIST_RULE)
        block.insert_rule(block.list_rules, self.LIST_RULE, before="list")

    def interrupt_containers(self, block: "BlockParser") -> None:
        """Make an admonition end the list or block quote before it, instead of being
        a lazy continuation of its last paragraph.

        The rules which do so are fixed in mistune. One of them, ``block_html``, has no
        other use, so it is extended to match admonitions too.
        """
        parse_block_html = block._methods["block_html"]

        def parse(block: "BlockParser", m: Match[str], state: "BlockState") -> Optional[int]:
            if self._first_line_re.match(state.src, m.start()):
                # A list with a parent is most likely nested in another one
                nested = state.parent is not None
                return (self.parse_admonition_in_list if nested else self.parse_admonition)(block, m, state)
            return parse_block_html(m, state)

        is_rule = "block_html" in block.rules
        pattern = "(?:{}|{})".format(block.specification["block_html"], self.PATTERN)
        block.register("block_html", pattern, parse)
        if not is_rule:
            block.rules.remove("block_html")

    def parse_admonition(
        self, block: "BlockParser", m: Match[str], state: "BlockState", in_list: bool = False
    ) -> Optional[int]:
        """Parse an admonition, and return the position of its end."""
        # `m` may come from a larger pattern, with other groups
        first_line = self._first_line_re.match(state.src, m.start())
        if not first_line:
            return None
        # The text of a list item may keep some indentation, as mistune only removes the
        # width of its marker, and not 4 spaces. It is not accepted elsewhere.
        if first_line.group(1) and not in_list:
            return None

        classes = self.parse_classes(first_line.group(2))
        title = first_line.group(3)
        if title is None:
            title = self.get_default_title(classes)
        text, end_pos = self.extract_content(state, first_line, in_list)
        children = self.parse_content(block, text, state)
        state.append_token(self.build_token(classes, title, children))
        return end_pos

    def parse_admonition_in_list(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Optional[int]:
        """Parse an admonition in a list item."""
        return self.parse_admonition(block, m, state, in_list=True)

    def parse_classes(self, text: str) -> List[str]:
        """Get the classes, the first of which is the type of the admonition."""
        return text.lower().split()

    def get_default_title(self, classes: List[str]) -> str:
        """Get the title of an admonition which does not set one."""
        return classes[0].capitalize()

    def extract_content(self, state: "BlockState", first_line: Match[str], in_list: bool) -> Tuple[str, int]:
        """Get the indented lines after the first line of an admonition, without their
        indentation, and the position of their end."""
        width = len(first_line.group(1)) + _TAB_LENGTH
        # In `- !!! note`, the following lines are not indented relative to the `!!!`, but
        # to the list, so what is left of their indentation depends on the marker
        after_marker = in_list and first_line.start() == 0

        lines: List[str] = []
        size = 0  # number of lines, up to the last one which is not blank
        pos = end_pos = min(first_line.end() + 1, state.cursor_max)
        while pos < state.cursor_max:
            newline = state.src.find("\n", pos)
            next_pos = state.cursor_max if newline < 0 else newline + 1
            line = state.src[pos:next_pos]
            pos = next_pos
            text = line.lstrip(" \t")
            if not text.strip():
                if after_marker and size and width < _TAB_LENGTH:
                    # Only the lines next to the marker may be indented by 4 spaces
                    # relative to the list. The rest of the content is by 8.
                    width += _TAB_LENGTH
                lines.append("\n")
                continue
            indent = len(line[: len(line) - len(text)].expandtabs(_TAB_LENGTH))
            if after_marker and not lines and 0 < indent < 2 * _TAB_LENGTH:
                width = indent
            if indent < width:
                break
            lines.append(" " * (indent - width) + text)
            size = len(lines)
            end_pos = pos
        return "".join(lines[:size]), end_pos

    def parse_content(self, block: "BlockParser", text: str, state: "BlockState") -> List[Dict[str, Any]]:
        """Parse the content of an admonition into tokens."""
        rules = block.rules
        if state.depth() >= block.max_nested_level - 1:
            rules = [rule for rule in rules if rule not in (self.RULE, self.LIST_RULE, "block_quote", "list")]
        child = state.child_state(text)
        block.parse(child, rules)
        return child.tokens

    def build_token(self, classes: List[str], title: str, children: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Return the token of an admonition. An empty title is omitted."""
        if title:
            title_token = {
                "type": "block_admonition_title",
                "text": title,
                "attrs": {"class_name": self.title_class},
            }
            children = [title_token, *children]
        return {
            "type": "block_admonition",
            "children": children,
            "attrs": {"classes": classes, "class_name": self.class_name},
        }


def admonition(md: "Markdown") -> None:
    """A mistune plugin to support admonitions, analogous to the ``admonition``
    extension of Python-Markdown. Use :class:`AdmonitionPlugin` to set options.

    Here is an example:

    .. code-block:: text

        !!! warning "Be careful"
            Some *text*.

    It will be converted into HTML:

    .. code-block:: html

        <div class="admonition warning">
        <p class="admonition-title">Be careful</p>
        <p>Some <em>text</em>.</p>
        </div>

    :param md: Markdown instance
    """
    AdmonitionPlugin()(md)
