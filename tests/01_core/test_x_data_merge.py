"""Two ``x-data`` on one element: the data comes back as it was written, or there is an error."""

import json
from html.parser import HTMLParser

import pytest

from ux_dom.alpinejs import DataSet
from ux_dom.dom.src.component import Fragment
from ux_dom.dom.src.dom_tag import attr
from ux_dom.dom.src.htmltags import div

TEXTS = ["it's", 'a "quoted" word', "back\\slash", "</script>", "a & b < c", "', 'open': true, 'x': '", '", "open": true, "x": "']


class _Data(HTMLParser):
    def __init__(self, node):
        super().__init__()
        self.found = []
        self.feed(node.__render__(pretty=False))

    def handle_starttag(self, tag, attrs):
        self.found.append(dict(attrs).get("x-data"))


def _raw(node):
    [found] = _Data(node).found
    return found


def _in_fragment(first, second):
    return Fragment(div(x_data=first), x_data=second)


def _in_dataset(first, second):
    with DataSet() as d:
        attr(x_data=first)
        attr(x_data=second)
        div()
    return d


both = pytest.mark.parametrize("merge", [_in_fragment, _in_dataset])
forms = pytest.mark.parametrize("form", [dict, json.dumps], ids=["dict", "json"])


@both
@forms
@pytest.mark.parametrize("text", TEXTS)
def test_a_value_comes_back_unchanged_and_adds_no_key(merge, form, text):
    first, second = {"name": text, "open": False}, {"size": 1, "note": text}
    assert json.loads(_raw(merge(form(first), form(second)))) == first | second


@both
def test_the_second_one_wins_a_key(merge):
    assert json.loads(_raw(merge({"a": 1, "b": 1}, {"b": 2}))) == {"a": 1, "b": 2}


@both
@pytest.mark.parametrize("other", ["dropdown()", "{ open: false }", "{'a': 1}", "[1]", "it's"])
def test_what_is_no_json_object_is_an_error_that_names_both(merge, other):
    for pair in ((other, '{"kept": 1}'), ('{"kept": 1}', other)):
        with pytest.raises(ValueError) as error:
            merge(*pair)
        assert repr(other) in str(error.value) and "kept" in str(error.value)


@both
@pytest.mark.parametrize("alone", ["dropdown()", "{ open: false }", "{'a': 1}"])
def test_one_alone_and_two_equal_ones_stay_as_written(merge, alone):
    assert _raw(merge(alone, alone)) == alone
    assert _raw(merge(None, alone)) == alone
    assert _raw(merge(alone, None)) == alone
    assert _raw(merge("", alone)) == _raw(merge(alone, "")) == alone


def test_each_child_keeps_its_own_data():
    group = Fragment(div(x_data={"n": 1}), div(x_data={"n": 2, "m": 2}), x_data={"g": 0})
    assert [json.loads(x) for x in _Data(group).found] == [{"n": 1, "g": 0}, {"n": 2, "m": 2, "g": 0}]
