"""Default HTML renderers for the tokens created by the ``admonition`` plugin."""

from typing import TYPE_CHECKING, Iterable

from mistune import escape

if TYPE_CHECKING:
    from mistune.core import BaseRenderer


def render_block_admonition(renderer: "BaseRenderer", text: str, classes: Iterable[str], class_name: str) -> str:
    return '<div class="' + escape(" ".join([class_name, *classes])) + '">\n' + text + "</div>\n"


def render_block_admonition_title(renderer: "BaseRenderer", text: str, class_name: str) -> str:
    return '<p class="' + escape(class_name) + '">' + text + "</p>\n"
