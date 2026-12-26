"""``str()`` of a parsed tree means what the tree means (parse, print, parse).

A value or text that looked like markup used to come back as markup.
"""

from __future__ import annotations

import html

import pytest

from ux_dom.dom.src.parse_html import Char, Data, Entity, TerminalElement, tokenize_html


def _shape(node):
    """Elements with their attributes, and the text between them as a reader sees it."""
    out = []
    for child in node:
        if isinstance(child, (Data, Entity, Char)):
            lead = {Entity: "&%s;", Char: "&#%s;"}.get(type(child))
            text = html.unescape(lead % child.data) if lead else child.data
            if out and isinstance(out[-1], str):
                out[-1] += text
            else:
                out.append(text)
        elif not isinstance(child, TerminalElement):
            out.append((child.name, dict(child.attrs), _shape(child)))
    return out


SOURCES = [
    # attributes
    '<a title="1&quot; x=&quot;2">t</a>',
    "<a title='1\" x=\"2'>t</a>",
    '<a title="&amp;quot;&amp;lt;">t</a>',
    '<img alt="1&quot; x=&quot;2">',
    '<svg><path d="1&quot; x=&quot;2"/></svg>',
    # text, also where a dropped end tag brings two pieces together
    "<p>&lt;b&gt; &amp;lt; 1 < 2 & 3</p>",
    "<</i>b>1",
    "<p><</i>script>1</p>",
    "1 &</i>lt;b",
    "<textarea>&lt;/textarea&gt;&lt;b&gt;</textarea>",
    "<title>&lt;b&gt; & 1</title>",
    "<noscript>&lt;b&gt;</noscript>",
    "<!-- 1 --!> 2 -->",
    "<![CDATA[</i><b>",
    # raw text stays as written
    '<script>if (1 < 2 && 3) x("</b>&lt;")</script>',
    '<style>a > b { content: "&lt;" }</style>',
    "<iframe>&lt;b&gt;</iframe>",
]


@pytest.mark.parametrize("decoded", [False, True])
@pytest.mark.parametrize("source", SOURCES)
def test_printing_a_parsed_tree_changes_nothing(source, decoded):
    tree = tokenize_html(source, convert_charrefs=decoded)
    printed = str(tree)
    again = tokenize_html(printed, convert_charrefs=decoded)
    assert _shape(again) == _shape(tree)
    if "CDATA" not in source:  # printed as a declaration, read back as a comment
        assert str(again) == printed


@pytest.mark.parametrize("tag", ["script", "style"])
def test_raw_text_is_not_escaped(tag):
    source = f"<{tag}>1 < 2 && '3' > \"&lt;\"</{tag}>"
    assert str(tokenize_html(source)) == source
