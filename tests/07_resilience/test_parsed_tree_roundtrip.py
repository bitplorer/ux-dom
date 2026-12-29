"""``str()`` of a parsed tree means what the tree means (parse, print, parse).

A value or text that looked like markup used to come back as markup.
"""

from __future__ import annotations

import html
import importlib.util
import random
import sys
from html.parser import HTMLParser

import pytest

from ux_dom.dom.src import parse_html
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
            elif text:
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
    # an element that ends with its start tag
    "<title/>1<b>2</b>",
    '<br/><svg><path d="1"/><path/></svg>2',
    # a CR only survives as a reference; an end tag alone makes an empty p
    '<a title="1&#13;2">1&#13;2</a>',
    "1</p>2",
    # raw text stays as written
    '<script>if (1 < 2 && 3) x("</b>&lt;")</script>',
    '<style>a > b { content: "&lt;" }</style>',
    "<iframe>&lt;b&gt;</iframe>",
    "<style/>&#60;<p></svg><iframe><select>&#<textarea><title/>",
    "<table>-->--!><style/><iframe></noscript>&#\"&nbsp;",
    "<path/><option><style/><script></table>&lt;<![CDATA[&#</noscript>",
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


@pytest.mark.parametrize(
    "source, printed",
    [
        ("<style/>1", "<style></style>1"),
        ("<br/>1", "<br/>1"),
        ("<svg><path/></svg>", "<svg><path/></svg>"),
    ],
)
def test_only_void_and_foreign_elements_print_self_closing(source, printed):
    assert str(tokenize_html(source)) == printed
    assert str(tokenize_html(source).deepcopy()) == printed


RAW = "'&#' &#62b &#x3Eg &#62; &#62 &amp;#; &#"


@pytest.mark.parametrize("decoded", [False, True])
@pytest.mark.parametrize("before", ["", "<style/>", '<p title="<script>">&#</p>'])
@pytest.mark.parametrize("tag", [*HTMLParser.CDATA_CONTENT_ELEMENTS, "!--"])
def test_raw_text_and_comments_are_kept_byte_for_byte(tag, before, decoded):
    end = "-->" if tag == "!--" else f"</{tag}>"
    open_tag = "<!--" if tag == "!--" else f"<{tag}>"
    tree = tokenize_html(before + open_tag + RAW + end, convert_charrefs=decoded)
    last = tree[-1] if tag == "!--" else tree[-1][0]
    assert last.data == RAW
    assert str(tree).endswith(open_tag + RAW + end)


def test_unfinished_references_in_text_values_and_names():
    source = '<a title="&#62b &#" x&#62b="1">&#62b&#62</a>'
    tree = tokenize_html(source, convert_charrefs=True)
    assert tree[0].attrs == {"title": ">b &#", "x&#62b": "1"}
    assert tree[0][0].data == ">b>"
    # The mark that the parser adds is never taken from the input.
    assert tokenize_html("<b>;\ud800</b>")[0][0].data == ";\ufffd"


# Without ``plaintext``: nothing can end it, so its end tag reads back as text.
PIECES = """
    < > & " ' = / ! -- --> --!> <!-- <![CDATA[ ]]> <!doctype <? </ /> 1 x=1
    &lt; &gt; &amp; &quot; &#13; &#10; &#60; &# lt; #60; &nbsp;
    <b> </b> <p> </p> <br> </br> <br/> <a|title=" <a|title=' <img|alt="
    <script> </script> <style> </style> <style/> <textarea> </textarea>
    <title> </title> <title/> <noscript> </noscript> <iframe> </iframe>
    <pre> </pre> <template> </template> <table> <tr> <td> </table> <select>
    <option> <form> </form> <svg> </svg> <svg/> <path/> <desc> <math> <mi>
    </math>
""".split()


def test_random_markup_survives_the_round_trip():
    rnd = random.Random(144)
    for _ in range(4000):
        pieces = rnd.choices(PIECES + ["\n", " "], k=rnd.randint(2, 9))
        source = "".join(pieces).replace("|", " ")
        decoded = rnd.random() < 0.5
        tree = tokenize_html(source, convert_charrefs=decoded)
        again = tokenize_html(str(tree), convert_charrefs=decoded)
        assert _shape(again) == _shape(tree), (source, decoded)


PLAINTEXT = ["<svg><plaintext>&lt;b&gt;1</plaintext></svg>", "<svg><plaintext><</i>b>1"]


@pytest.mark.parametrize("decoded", [False, True])
@pytest.mark.parametrize("source", PLAINTEXT)
@pytest.mark.parametrize("raw", [True, False], ids=["3.14.7", "3.14.0"])
def test_plaintext_is_raw_only_where_the_tokenizer_reads_it_raw(
    monkeypatch, raw, source, decoded
):
    """Python 3.14.0 reads only ``script`` and ``style`` raw."""
    if not raw:
        real = HTMLParser.set_cdata_mode

        def set_cdata_mode(self, elem, **kwargs):
            if elem != "plaintext":
                real(self, elem, **kwargs)

        monkeypatch.setattr(HTMLParser, "CDATA_CONTENT_ELEMENTS", ("script", "style"))
        monkeypatch.setattr(HTMLParser, "RCDATA_CONTENT_ELEMENTS", (), raising=False)
        monkeypatch.setattr(HTMLParser, "set_cdata_mode", set_cdata_mode)
    # The module looks at the tokenizer once, on import: load a second copy.
    spec = importlib.util.spec_from_file_location("parse_html_copy", parse_html.__file__)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)  # a dataclass looks it up
    spec.loader.exec_module(module)
    tree = module.tokenize_html(source, convert_charrefs=decoded)
    names = [node.name for node in tree.walk() if node.name]
    assert names == ["svg", "plaintext"]
    again = module.tokenize_html(str(tree), convert_charrefs=decoded)
    assert [node.name for node in again.walk() if node.name] == names
