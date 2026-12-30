"""Text of any length and any code point renders; what it costs is bounded."""

from __future__ import annotations

import asyncio
import gc

import pytest

from ux_dom.dom import a, div, img, script
from ux_dom.dom.src.ext import Tags
from ux_dom.dom.src.html_string import create_dynamic_element, defHTML
from ux_dom.dom.src.utils import raw
from ux_dom.dom.src.utils.dom_util import UNSAFE_URL, _css_urls
from ux_dom.response import sanitize_html
from ux_dom.response.serialize import prepare_html_body, prepare_html_stream, to_html_bytes

COLON = "&#" + "0" * 6000 + "58;"
HUGE = "&#" + "9" * 6000 + ";"


@pytest.mark.parametrize("ref", [HUGE, HUGE[:-1], COLON])
def test_a_long_character_reference_renders(ref):
    assert "<a" in str(a("x", href="/a?q=" + ref))
    assert "<img" in str(img(srcset=f"/a?q={ref} 1x"))
    assert "<div" in str(div(sse_connect="/a?q=" + ref, style=f"color:red;content:'{ref}'"))
    for html in (f'<a href="/a?q={ref}">x</a>', f"<p title='{ref}'>x{ref}</p>", f"<pre>{ref}x</pre>"):
        assert "x" in sanitize_html(html)


def test_leading_zeros_of_a_reference_do_not_hide_a_scheme():
    url = "javascript" + COLON + "x()"
    assert UNSAFE_URL in str(a("x", href=url))
    assert "href" not in sanitize_html(f'<a href="{url}">x</a>')


class _Char(str):
    joined = 0

    def __radd__(self, left):
        _Char.joined += len(left)
        return str(left) + str(self)


class _Text(str):
    def __getitem__(self, key):
        part = str.__getitem__(self, key)
        return part if isinstance(key, slice) else _Char(part)


def test_a_css_value_is_read_without_copying_it_per_character():
    assert _css_urls(_Text("a" * 2000 + " URL(/x.png)"), declarations=True) == ["/x.png"]
    assert _Char.joined < 2000


def test_the_classes_of_custom_elements_are_bounded():
    for n in range(2000):
        defHTML(f"<x-{n}>t</x-{n}>", allow_custom_elements=["x-*"])[0].__render__(pretty=False)
    gc.collect()
    kept = [c for c in Tags.__subclasses__() if str(getattr(c, "tagname", "")).startswith("x-")]
    assert len(kept) <= 1000


@pytest.mark.parametrize("point", ["\ud800", "\udbff", "\udc00", "\udfff"])
def test_a_lone_surrogate_does_not_break_the_page(point):
    async def joined(stream):
        return "".join([part async for part in stream])

    tree = div("é" + point, point, script(raw(f"'{point}'")), title=point, data_x={"a": point})
    outs = [
        str(tree),
        tree.__render__(pretty=False),
        asyncio.run(joined(tree.__async_render__(pretty=False))),
        sanitize_html(f"<p title='{point}'>é{point}</p>"),
        prepare_html_body("é" + point),
        asyncio.run(joined(prepare_html_stream("é" + point))),
        to_html_bytes("é" + point).decode(),
    ]
    for out in outs:
        assert "é\ufffd" in out
        out.encode("utf-8")
