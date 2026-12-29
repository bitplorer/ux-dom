"""What ``render()`` may return: painted, read and grouped the same for both classes (#162)."""
import pytest
from markupsafe import Markup

from ux_dom.dom.src.component import Component, Fragment, ReactiveComponent
from ux_dom.dom.src.htmltags import div, span
from ux_dom.dom.src.utils.dom_util import raw


class Inner(Component):
    def render(self):
        return span("in")


def _component(base, shape):
    class Shown(base):
        def render(self):
            return shape()

    return Shown()


SHAPES = {
    "tag": (lambda: span("t"), "<span>t</span>"),
    "text": (lambda: "a & b", "a &amp; b"),
    "trusted text": (lambda: Markup("<b>t</b>"), "<b>t</b>"),
    "raw": (lambda: raw("<b>t</b>"), "<b>t</b>"),
    "nested component": (lambda: Inner(), "<span>in</span>"),
    "empty list": (lambda: [], ""),
    "list of one text": (lambda: ["<i>t</i>"], "&lt;i&gt;t&lt;/i&gt;"),
    "tuple of one text": (lambda: ("t",), "t"),
    "list of one trusted text": (lambda: [raw("<b>t</b>")], "<b>t</b>"),
    "list of one tag": (lambda: [span("t")], "<span>t</span>"),
    "list of one component": (lambda: [Inner()], "<span>in</span>"),
    "list of several": (lambda: ["<i>", span("t"), Inner()], "&lt;i&gt;<span>t</span><span>in</span>"),
    "number": (lambda: 3, "3"),
    "generator": (lambda: (text for text in "ab"), "ab"),
}


@pytest.mark.parametrize("base", [Component, ReactiveComponent])
@pytest.mark.parametrize("name", SHAPES)
def test_render_may_return(base, name):
    shape, html = SHAPES[name]
    assert _component(base, shape).__render__(pretty=False) == html
    page = div(Fragment(_component(base, shape), className="g"))
    grouped = html.replace("<span>", '<span class="g">')
    assert page.__render__(pretty=False) == f"<div>{grouped}</div>"
    shown = _component(base, shape)
    spans = html.count("<span>")
    assert len(shown.get(span)) == len(div(shown).get(span)) == spans
    assert (span in shown) is bool(spans)
    assert shown.matches(base)


@pytest.mark.parametrize("base", [Component, ReactiveComponent])
def test_render_that_returns_none_raises(base):
    with pytest.raises(ValueError, match="must return a value"):
        _component(base, lambda: None).__render__()

@pytest.mark.parametrize("base", [Component, ReactiveComponent])
@pytest.mark.parametrize(
    "shape",
    [
        lambda: {"class": "g"},
        lambda: [{"class": "g"}],
        lambda: [span("t"), {"class": "g"}],
        lambda: ["t", [{"class": "g"}]],
        lambda: (part for part in (span("t"), {"class": "g"})),
    ],
    ids=["alone", "list of one", "longer list", "nested list", "generator"],
)
def test_attributes_without_a_tag_raise(base, shape):
    with pytest.raises(TypeError, match="Shown.*on a tag that render"):
        _component(base, shape).__render__()


@pytest.mark.parametrize("base", [Component, ReactiveComponent])
def test_the_live_children_of_another_tag_are_all_painted(base):
    shown = _component(base, lambda: div(span("a"), span("b"), span("c"), span("d")).children)
    assert shown.__render__(pretty=False) == "<span>a</span><span>b</span><span>c</span><span>d</span>"
