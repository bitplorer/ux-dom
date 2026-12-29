"""What a group gives its children arrives, whether the child is a tag, a Component or a group itself."""

import json
import re

import pytest

from ux_dom import Component, Fragment
from ux_dom.alpinejs import DataSet
from ux_dom.dom.src.dom_tag import attr
from ux_dom.dom.src.htmltags import div, span


def _fragment(name, value, *children):
    return Fragment(*children, **{name: value})


def _dataset(name, value, *children):
    with DataSet() as d:
        attr(**{name: value})
        d.add(*children)
    return d


groups = pytest.mark.parametrize("group", [_fragment, _dataset])


def _html(node):
    return node.__render__(pretty=False)


def _component(*roots):
    class Mine(Component):
        def render(self):
            return roots[0] if len(roots) == 1 else list(roots)

    return Mine()


@groups
@pytest.mark.parametrize(
    "name, own, given",
    [
        ("class", "one", "two"),
        ("style", "color:red", "margin:0"),
        ("x-data", {"a": 1, "b": 1}, {"b": 2}),
        ("@click", "a()", "b()"),
        ("x-transition", "opacity", "scale"),
        ("x-show", "a", "b"),
        ("hx-get", "/a", "/b"),
        ("data-x", "a", "b"),
        ("aria-label", "a", "b"),
        ("id", "a", "b"),
    ],
)
def test_a_component_gets_what_its_tag_would_get(group, name, own, given):
    as_tag = _html(group(name, given, div("x", **{name: own})))
    assert _html(group(name, given, _component(div("x", **{name: own})))) == as_tag
    assert _html(group(name, given, _component(_component(div("x", **{name: own}))))) == as_tag


@groups
def test_the_group_wins_a_key_and_the_component_keeps_the_others(group):
    html = _html(group("x-data", {"b": 2}, _component(div(x_data={"a": 1, "b": 1}))))
    assert json.loads(re.search("x-data='([^']*)'", html)[1]) == {"a": 1, "b": 2}


@groups
def test_data_of_a_component_that_cannot_be_merged_is_named(group):
    with pytest.raises(ValueError, match=r"dropdown\(\).*'a': 1"):
        group("x-data", {"a": 1}, _component(div(x_data="dropdown()")))


def test_a_binding_of_a_component_warns_as_a_tag_does():
    with pytest.warns(UserWarning, match="x-bind"):
        Fragment(_component(div(**{":title": "a"})), **{":title": "b"})


@groups
@pytest.mark.parametrize("child", [_component, Fragment], ids=["component", "fragment"])
def test_a_child_with_several_tags_hands_it_on(group, child):
    html = _html(group("class", "g", child(div("x", className="own"), span("y"))))
    assert html == '<div class="own g">x</div><span class="g">y</span>'


class _Rendered:
    """Not a tag, but gives one: what a ux-compose component is."""

    def __iter__(self):
        return iter([div("x", className="own")])


@groups
@pytest.mark.parametrize(
    "child",
    [
        lambda: _Rendered(),
        lambda: (div("x", className="own") for _ in "1"),
        lambda: [[div("x", className="own")]],
    ],
    ids=["object", "generator", "list_in_list"],
)
def test_a_child_that_gives_tags_when_read_hands_it_on(group, child):
    assert _html(group("class", "g", child())) == '<div class="own g">x</div>'


@groups
def test_an_id_goes_to_one_tag_only(group):
    html = _html(group("id", "one", Fragment(div("x"), span("y")), div("z")))
    assert html == '<div id="one">x</div><span>y</span><div>z</div>'


def test_a_group_in_a_group_gives_its_own_and_the_outer_one_to_a_later_child():
    inner = Fragment(div("x"), className="in")
    outer = Fragment(inner, className="out")
    inner.add(span("y"))
    assert _html(outer) == '<div class="in out">x</div><span class="in out">y</span>'
