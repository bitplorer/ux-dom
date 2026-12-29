"""String HTML over a limit is refused, not cut short."""

from __future__ import annotations

import asyncio

import pytest

from ux_dom import Fragment
from ux_dom.dom import defHTML, div, iframe
from ux_dom.dom.htmlelement import HTMLElement
from ux_dom.dom.src import htmltags, parse_html
from ux_dom.dom.src.parse_html import HtmlLimits
from ux_dom.dom.src.utils import raw
from ux_dom.response import (
    HtmlTooLarge,
    configure_html_limits,
    sanitize_html,
    sanitize_html_stream,
)

OF_SIZE = {
    "chars": lambda n: "x" * n,
    "nodes": lambda n: "<p>" * (n - 1) + "x",
    "open_elements": lambda n: "<b>" * n + "x",
}


@pytest.fixture(autouse=True)
def _own_limits(monkeypatch):
    monkeypatch.setattr(parse_html, "_limits", HtmlLimits(nodes=600))


@pytest.mark.parametrize("name", sorted(OF_SIZE))
def test_a_string_over_a_limit_is_refused(name):
    limit = getattr(parse_html._limits, name)
    assert "x" in sanitize_html(OF_SIZE[name](limit))
    with pytest.raises(HtmlTooLarge, match=rf"configure_html_limits\({name}="):
        sanitize_html(OF_SIZE[name](limit + 1))


@pytest.mark.parametrize("part", ["<", "&", "&amp;", "&#38;", "<!-- -->", "<br>", "</p>"])
def test_every_part_of_a_string_counts(part):
    with pytest.raises(HtmlTooLarge, match="nodes="):
        sanitize_html(part * 601)


def test_the_app_raises_a_limit_in_one_place():
    configure_html_limits(chars=20)
    with pytest.raises(HtmlTooLarge):
        sanitize_html("<p>more than twenty</p>")
    assert configure_html_limits(chars=30) == HtmlLimits(chars=30, nodes=600)
    assert "twenty" in sanitize_html("<p>more than twenty</p>")


@pytest.mark.parametrize(
    "use",
    [
        defHTML,
        lambda text: str(Fragment(text)),
        lambda text: str(HTMLElement(text)),
        lambda text: str(iframe(srcdoc=text)),
        lambda text: list(sanitize_html_stream([text[:900], text[900:]])),
    ],
)
def test_every_way_in_has_the_limits(use):
    with pytest.raises(HtmlTooLarge):
        use("<b>" * 513)


def test_a_stream_is_as_long_as_it_likes():
    configure_html_limits(chars=100, nodes=5, open_elements=2)

    async def chunks():
        for _ in range(200):
            yield "<p>x</p>\n"

    async def read():
        return "".join([piece async for piece in sanitize_html_stream(chunks())])

    assert asyncio.run(read()).count("<p>") == 200


def test_trees_and_trusted_markup_have_no_limit():
    configure_html_limits(chars=5, nodes=1, open_elements=1)
    assert str(div(div(div("long text")), raw("<p><b>trusted</b></p>"))).count("<div>") == 3


@pytest.mark.parametrize("value", [0, -1, 1.5, True, None, "9"])
def test_a_limit_is_a_positive_int(value):
    before = parse_html._limits
    with pytest.raises(ValueError, match="positive int"):
        configure_html_limits(chars=value)
    with pytest.raises(TypeError):
        configure_html_limits(depth=9)
    assert parse_html._limits == before


def test_within_the_limits_the_work_follows_the_size(monkeypatch):
    steps = 0
    rules = htmltags._html_rules

    def counted(*args):
        nonlocal steps
        steps += 1
        return rules(*args)

    monkeypatch.setattr(htmltags, "_html_rules", counted)
    for siblings in (1, 40):
        steps = 0
        text = "<p><svg><desc>" * 170 + "<pre>\n\n</pre>" * siblings
        sanitize_html(text)
        assert 0 < steps < 4 * text.count("<")
