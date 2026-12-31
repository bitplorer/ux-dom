"""Every way to set an attribute gives the same name and value."""

import pytest

from ux_dom.alpinejs.dataset import DataSet
from ux_dom.dom import div, input_
from ux_dom.dom.src.component import Component, Fragment, MergeClassAttribute
from ux_dom.dom.src.csstags import CSSClass
from ux_dom.dom.src.dom_tag import attr
from ux_dom.dom.src.svgtags import circle


def _keyword(tag, name, value):
    return tag(**{name: value})


def _item(tag, name, value):
    node = tag()
    node[name] = value
    return node


def _attr(tag, name, value):
    with tag() as node:
        attr(**{name: value})
    return node


def _component(tag):
    class Card(Component):
        def render(self):
            return tag()

    return Card()


def _component_item(tag, name, value):
    card = _component(tag)
    card[name] = value
    return card


def _component_attr(tag, name, value):
    with _component(tag) as card:
        attr(**{name: value})
    return card


def _group_keyword(tag, name, value):
    return Fragment(tag(), **{name: value})


def _group_item(group):
    def write(tag, name, value):
        node = group()
        node[name] = value
        node._add(tag())
        return node

    return write


WAYS = {
    "item": _item,
    "attr": _attr,
    "component item": _component_item,
    "component attr": _component_attr,
    "group keyword": _group_keyword,
    "group item": _group_item(Fragment),
    "class group item": _group_item(MergeClassAttribute),
    "dataset item": _group_item(DataSet),
}
CASES = [
    (div, "hx_on__after_request", "run()"),
    (div, "hx_on_click", "run()"),
    (div, "hx_get", "/x"),
    (div, "data_a__b", "1"),
    (div, "aria_expanded", False),
    (div, "x_data", {"open": False}),
    (div, "x_on_click_dot_away", "open = false"),
    (div, "x_bind_class", "c"),
    (div, "__title", "t"),
    (div, "className", "c"),
    (div, "class_", "c"),
    (div, "x_cloak", True),
    (div, "data-x", "1"),
    (div, "_", "on click"),
    (input_, "disabled", True),
    (input_, "disabled", False),
    (circle, "stroke_width", "2"),
    (circle, "xlink_href", "#a"),
]


@pytest.mark.parametrize("way", WAYS.values(), ids=WAYS)
@pytest.mark.parametrize("tag, name, value", CASES)
def test_every_way_writes_what_the_keyword_writes(way, tag, name, value):
    assert str(way(tag, name, value)) == str(_keyword(tag, name, value))


@pytest.mark.parametrize("way", [_keyword, *WAYS.values()], ids=["keyword", *WAYS])
@pytest.mark.parametrize("value", [_item, len, "x".upper, lambda: 1], ids=["function", "builtin", "method", "lambda"])
def test_no_way_takes_a_function(way, value):
    with pytest.raises(TypeError, match="data-x: an attribute cannot be a function"):
        str(way(div, "data_x", value))


def test_an_object_that_writes_itself_can_be_called_too():
    class Action:
        def __call__(self): ...

        def __get__(self, instance, owner): ...

        def __str__(self):
            return "save"

    assert str(div(data_x=Action())) == str(div(data_x="save"))


@pytest.mark.parametrize("make", [lambda tag: tag(), _component], ids=["tag", "component"])
@pytest.mark.parametrize("tag, name, value", CASES)
def test_an_item_is_read_and_deleted_by_the_name_it_was_set_with(make, tag, name, value):
    node = make(tag)
    empty = str(node)
    node[name] = value
    assert node[name] == node[tag.clean_attribute(name)]
    del node[name]
    assert str(node) == empty


def test_a_style_rule_takes_an_item_as_it_takes_a_keyword():
    rule = CSSClass()
    rule["font_size"] = "1px"
    assert str(rule) == str(CSSClass(font_size="1px"))


def test_python_attributes_are_not_cleaned():
    node = div(entry="e", html="h")
    assert not hasattr(node, "_entry")
    assert not hasattr(node, "_html")
    assert node.entry == "e"
