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


@pytest.mark.parametrize("why", ["render", "group"])
def test_a_failed_change_keeps_a_tag_that_a_field_holds(why):
    @dataclass(eq=False)
    class Panel(ReactiveComponent):
        n: int = 0
        body: object = None

        def render(self, n=0, body=None):
            if n == 0:
                return div("n0", body)
            body["x-data"] = "dropdown()"
            if why == "render":
                div(body)
                raise ValueError("broken")
            return body

    c = Panel(body=span("b"))
    page = Fragment(c, x_data={"a": 1}, className="g")
    before = _html(page)
    c.n = 1
    for _ in range(2):
        with pytest.raises(ValueError):
            _html(page)
        assert _html(page) == before
        c.n = 1


@pytest.mark.parametrize(
    "show",
    [lambda tab: tab, lambda tab: Fragment(tab), lambda tab: _component(tab), lambda tab: [tab, span("s")]],
    ids=["tag", "fragment", "component", "list"],
)
def test_a_tag_that_comes_back_takes_a_group_once(show):
    tabs = [div("a", **{"@click": "own()"}), div("b", **{"@click": "own()"})]

    @dataclass(eq=False)
    class Tabs(ReactiveComponent):
        i: int = 0

        def render(self, i=0):
            return show(tabs[i])

    c = Tabs(i=1)
    page = Fragment(Fragment(c, className="in"), **{"class": "out", "@click": "x()"})
    for i in (0, 1, 0, 1):
        c.i = i
        assert f'<div @click="own(); x()" class="in out">{"ab"[i]}</div>' in _html(page)


def test_a_value_that_contains_itself_paints():
    @dataclass(eq=False)
    class First(ReactiveComponent):
        rows: list = field(default_factory=list)

        def render(self, rows=()):
            return div(rows[0])

    loop = ["a"]
    loop.append({"again": loop})
    c = First(rows=loop)
    assert _html(c) == "<div>a</div>"
    c.rows = ["b"]
    assert _html(c) == "<div>b</div>"


def test_a_new_page_around_the_same_component_starts_anew():
    c, plain = One(n=1), div("p")
    for i in range(5):
        page = Fragment(Fragment(c, className="in"), className=f"g{i}", data_v=str(i))
        assert _html(page) == f'<div class="own in g{i}" data-v="{i}">n1</div>'
        assert len(c._ux_dom_given) == 2
    c.n = 2
    assert _html(page) == '<div class="own in g4" data-v="4">n2</div>'
    before = set(vars(plain))
    Fragment(plain, data_v="1")
    assert set(vars(plain)) == before
