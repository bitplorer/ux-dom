"""After a change a ReactiveComponent shows the new content only, wherever it is on the page."""

import asyncio
import threading
from dataclasses import dataclass, field

import pytest

from ux_dom import Component, Document, Fragment, ReactiveComponent
from ux_dom.alpinejs import DataSet
from ux_dom.dom.src.htmltags import div, li, span, ul


@dataclass(eq=False)
class One(ReactiveComponent):
    n: int = 0

    def render(self, n=0):
        return div(f"n{n}", className="own")


@dataclass(eq=False)
class Many(ReactiveComponent):
    n: int = 0

    def render(self, n=0):
        return [div(f"n{n}"), span(f"n{n}")]


@dataclass(eq=False)
class Rows(ReactiveComponent):
    rows: list = field(default_factory=list)

    def render(self, rows=()):
        return ul(*[li(row) for row in rows])


def _html(node):
    return node.__render__(pretty=False)


def _component(*roots):
    class Mine(Component):
        def render(self):
            return roots[0] if len(roots) == 1 else list(roots)

    return Mine()


def _dataset(child):
    with DataSet() as d:
        d.add(child)
    return d


async def _stream(node):
    return "".join([part async for part in node.__async_render__(pretty=False)])


@pytest.mark.parametrize("cls", [One, Many])
@pytest.mark.parametrize(
    "around",
    [
        lambda c: c,
        lambda c: div(c),
        lambda c: Fragment(c),
        lambda c: Fragment(Fragment(c)),
        lambda c: Fragment([span("a"), c]),
        _dataset,
        lambda c: _component(c),
        lambda c: _component(c, span("b")),
        lambda c: _component(Fragment(c)),
        lambda c: Document()(c),
    ],
    ids="alone tag fragment nested list dataset component component_list component_fragment document".split(),
)
def test_a_change_shows_wherever_the_component_is(cls, around):
    c = cls(n=1)
    page = around(c)
    assert "n1" in _html(page)
    for n in (2, 3):
        c.n = n
        html = _html(page)
        assert f"n{n}" in html and f"n{n - 1}" not in html
        assert asyncio.run(_stream(page)) == html


def test_a_shorter_list_leaves_no_old_rows():
    c = Rows(rows=["a", "b", "c"])
    c.rows = ["d"]
    assert _html(c) == "<ul><li>d</li></ul>"
    c.rows = []
    assert _html(c) == "<ul></ul>"


def test_children_added_by_hand_stay_after_the_new_ones():
    c = Rows(rows=["a", "b"])
    c.add(li("mine"))
    c.rows = ["d"]
    assert _html(c) == "<ul><li>d</li><li>mine</li></ul>"
    c.rows = ["d", "e", "f"]
    assert _html(c) == "<ul><li>d</li><li>e</li><li>f</li><li>mine</li></ul>"


def test_the_attributes_of_a_group_are_given_again():
    one, many = One(n=1), Many(n=1)
    page = Fragment(Fragment(one, className="in"), many, className="out", id="first")
    for n in (2, 3):
        one.n = many.n = n
        assert _html(page) == (
            f'<div class="own in out" id="first">n{n}</div>'
            f'<div class="out">n{n}</div><span class="out">n{n}</span>'
        )


def test_a_tag_that_render_returns_every_time_gets_them_once():
    @dataclass(eq=False)
    class Kept(ReactiveComponent):
        n: int = 0

        def __post_init__(self):
            self.box = div("x")
            super().__post_init__()

        def render(self, n=0):
            return self.box

    c = Kept(n=1)
    page = Fragment(c, className="g")
    c.n = 2
    assert _html(page) == '<div class="g">x</div>'


def test_a_change_that_cannot_take_them_leaves_the_old_tree():
    @dataclass(eq=False)
    class Open(ReactiveComponent):
        data: object = None

        def render(self, data=None):
            return div("x", x_data=data)

    c = Open(data={"a": 1})
    page = Fragment(c, x_data={"b": 2})
    before = _html(page)
    c.data = "dropdown()"
    with pytest.raises(ValueError, match="cannot merge x-data"):
        _html(page)
    assert _html(page) == before and c.data == {"a": 1}


@dataclass
class User:
    name: str


def test_render_gets_the_real_value_and_a_change_inside_it_shows():
    @dataclass(eq=False)
    class Card(ReactiveComponent):
        user: object = None
        parts: list = field(default_factory=list)

        def render(self, user=None, parts=()):
            return div(user.name, *parts)

    c = Card(user=User("ann"), parts=[span("p")])
    page = Fragment(c)
    c.user.name = "bob"
    assert _html(page) == "<div>bob<span>p</span></div>"
    c.parts.append(span("q"))
    assert _html(page) == "<div>bob<span>p</span><span>q</span></div>"


def test_a_field_that_cannot_be_copied_hides_no_change():
    @dataclass(eq=False)
    class Locked(ReactiveComponent):
        n: int = 0
        lock: object = field(default_factory=threading.Lock)

        def render(self, n=0, lock=None):
            return div(str(n))

    c = Locked(n=1)
    assert _html(c) == "<div>1</div>"
    c.n = 2
    assert _html(c) == "<div>2</div>"


def test_the_page_around_the_component_is_not_copied():
    class Page(Component):
        def render(self, child):
            return div(child)

        def __deepcopy__(self, memo):
            raise AssertionError("copied")

    c = One(n=1)
    page = Page(c)
    c.n = 2
    assert "n2" in _html(page)
    assert c.to_dict() == {"n": 2}
