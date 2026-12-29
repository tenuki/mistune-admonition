"""
mistune_admonition
~~~~~~~~~~~~~~~~~~

An admonition plugin for mistune, with the syntax and the HTML of the
``admonition`` extension of Python-Markdown.
"""

from .plugin import AdmonitionPlugin, admonition
from .renderers import render_block_admonition, render_block_admonition_title

__all__ = [
    "AdmonitionPlugin",
    "admonition",
    "render_block_admonition",
    "render_block_admonition_title",
]

__version__ = "0.1.0"
