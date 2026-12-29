"""After a change a ReactiveComponent shows the new content only, wherever it is on the page."""

import asyncio
import random
import threading
from dataclasses import dataclass, field

import pytest

from ux_dom import Component, Document, Fragment, ReactiveComponent
from ux_dom.alpinejs import DataSet
from ux_dom.dom.src.htmltags import div, li, span, ul
from ux_dom.dom.src.utils.dom_util import raw
from markupsafe import Markup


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


def test_what_the_next_paint_would_lose_is_refused():
    c = One(n=1)
    with pytest.raises(TypeError, match="Make them a field"):
        c.add(span("x"))
    with pytest.raises(TypeError, match="Make them a field"):
        with c:
            span("x")
    with pytest.raises(TypeError, match="'class' cannot be set.*Fragment"):
        c["class"] = "x"
    with pytest.raises(TypeError, match="'class' cannot be set or deleted.*Fragment"):
        del c["class"]
    assert _html(c) == '<div class="own">n1</div>'


@pytest.mark.parametrize("once", [lambda: (r for r in "ab"), lambda: iter(["a"]), lambda: map(str, "ab")])
def test_a_value_that_can_be_read_once_is_refused(once):
    with pytest.raises(TypeError, match="rows is a .* a tuple or a list"):
        Rows(rows=once())
    c = Rows(rows=["a"])
    c.rows = once()
    with pytest.raises(TypeError, match="rows is a .* a tuple or a list"):
        _html(c)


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


def test_data_that_a_group_cannot_merge_raises_at_every_paint():
    @dataclass(eq=False)
    class Open(ReactiveComponent):
        data: object = None

        def render(self, data=None):
            return div("x", x_data=data)

    c = Open(data={"a": 1})
    page = Fragment(c, x_data={"b": 2})
    before = _html(page)
    c.data = "dropdown()"
    for _ in range(2):
        with pytest.raises(ValueError, match="cannot merge x-data"):
            _html(page)
    c.data = {"a": 1}
    assert _html(page) == before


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
    c.n = 0
    del c.body["x-data"]
    assert _html(page) == before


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
    c = One(n=1)
    for i in range(5):
        page = Fragment(Fragment(c, className="in"), className=f"g{i}", data_v=str(i))
        assert _html(page) == f'<div class="own in g{i}" data-v="{i}">n1</div>'
    c.n = 2
    assert _html(page) == '<div class="own in g4" data-v="4">n2</div>'


@pytest.mark.parametrize("wrap", [lambda inner: inner, Fragment, _component], ids=["itself", "fragment", "component"])
def test_a_component_that_shows_another_one(wrap):
    @dataclass(eq=False)
    class Out(ReactiveComponent):
        n: int = 0
        inner: object = None

        def render(self, n=0, inner=None):
            shown = wrap(inner)
            if n == 3:
                raise ValueError("broken")
            return shown

    c = Out(inner=One(n=0))
    page = Fragment(c, **{"class": "g", "@click": "x()"})
    for c.n, c.inner.n in ((0, 1), (1, 1), (2, 2), (3, 3), (4, 3), (4, 5)):
        if c.n == 3:
            with pytest.raises(ValueError):
                _html(page)
        else:
            want = f'<div @click="x()" class="own g">n{c.inner.n}</div>'
            assert _html(page) == want == _html(page)


def test_every_component_renders_once_per_paint_however_deep():
    calls = []

    @dataclass(eq=False)
    class Deep(ReactiveComponent):
        level: int = 0

        def render(self, level=0):
            calls.append(level)
            return div(Deep(level=level - 1)) if level else div("end")

    for pretty in (False, True):
        Fragment(Deep(level=9), className="g").__render__(pretty=pretty)
        assert calls == list(range(9, -1, -1))
        calls.clear()


@pytest.mark.parametrize(
    "shown, html",
    [
        ("a <i>b</i>", "a <i>b</i>"),
        (Markup("a <i>b</i>"), "a <i>b</i>"),
        (lambda: raw("<u>r</u>"), "<u>r</u>"),
        (lambda: [raw("<u>r</u>"), span("s")], '<u>r</u><span class="g">s</span>'),
        (lambda: [], ""),
        (lambda: Fragment("t"), "t"),
        (lambda: span("s"), '<span class="g">s</span>'),
    ],
    ids="text markup raw list nothing fragment tag".split(),
)
def test_what_render_may_return(shown, html):
    class Shown(ReactiveComponent):
        def render(self):
            return shown() if callable(shown) else shown

    page = div(Fragment(Shown(), className="g"))
    want = html.replace("<i>", '<i class="g">') if shown == "a <i>b</i>" and type(shown) is str else html
    assert _html(page) == _html(page) == f"<div>{want}</div>"
    assert _html(Shown()) == want.replace(' class="g"', "")


@pytest.mark.parametrize("shown", [lambda: span("a"), lambda: "a", lambda: Fragment(One(n=1)), lambda: Fragment(span("a"))])
def test_the_first_paint_looks_like_the_second(shown):
    class Shown(ReactiveComponent):
        def render(self):
            return shown()

    page = div(Shown(), span("c"))
    first = page.__render__()
    assert first == page.__render__()
    assert first == div(shown(), span("c")).__render__()  # no newline that shows as a space


def test_get_on_the_page_finds_what_is_there_now():
    @dataclass(eq=False)
    class Named(ReactiveComponent):
        n: int = 0

        def render(self, n=0):
            return div(id=f"i{n}")

    c = Named(n=0)
    page = div(c)
    _html(page)
    c.n = 1
    assert page.get(id="i0") == []
    assert len(page.get(id="i1")) == 1
    assert page.get(Named) == [c]


def test_two_groups_in_each_other_do_not_hang():
    one, two = Fragment(className="a"), Fragment(className="b")
    one.add(two)
    two.add(one)
    two.add(div("q"), One(n=1))
    assert "q" in _html(two) and "n1" in _html(two)
    Fragment(two, className="c")


def _leaf(path, n):
    return div(f"{path}={n}", id=f"{path}={n}", **{"class": "own", "@click": "own()"})


INSIDE = {
    "itself": lambda k: k,
    "fragment": lambda k: Fragment(k),
    "group": lambda k: Fragment(k, **{"class": "w", "@click": "w()"}),
    "component": lambda k: _component(k),
    "list": lambda k: [k, span("s", className="own")],
    "tag": lambda k: div(k, className="own"),
    "component_list": lambda k: _component(k, span("t")),
    "deep": lambda k: Fragment(_component(Fragment(k))),
}
AROUND = {
    "tag": lambda c: div(c),
    "group": lambda c: Fragment(c, **{"class": "g", "@click": "g()", "id": "one"}),
    "groups": lambda c: Fragment(_component(Fragment(c, className="in")), **{"class": "g", "@click": "g()"}),
    "second": lambda c: Fragment(div("a"), c, className="g", id="one"),
    "tag_in_group": lambda c: Fragment(div(c), className="g"),
}


@dataclass(eq=False)
class Any(ReactiveComponent):
    """``shape``: for each level how it wraps its content, and whether it keeps the content."""

    path: str = "0"
    n: int = 0
    fail: bool = False
    shape: tuple = ()
    values: dict = field(default_factory=dict)
    live: dict = field(default_factory=dict)
    kept: dict = field(default_factory=dict)

    def render(self, path, n, fail, shape, values, live, kept):
        live[path] = self
        (wrap, keep), *below = shape
        key = 0 if below else n % 2
        if not keep or key not in kept:
            below_path = path + ".0"
            kept[key] = (
                Any(path=below_path, n=values.get(below_path, 0), shape=tuple(below), values=values, live=live)
                if below
                else _leaf(path, key if keep else n)
            )
        shown = INSIDE[wrap](kept[key])
        if fail:
            raise ValueError("broken")
        return shown


@pytest.mark.parametrize("seed", range(150))
def test_after_any_changes_the_page_paints_like_one_built_new(seed):
    pick = random.Random(seed)
    shape = tuple((pick.choice(list(INSIDE)), pick.random() < 0.5) for _ in range(pick.randint(1, 3)))
    if shape[-1] == ("group", True):  # render() itself would write the class on its kept tag again
        shape = (*shape[:-1], ("group", False))
    around = pick.choice(list(AROUND))
    top = Any(shape=shape)
    page = AROUND[around](top)

    def built_new():
        values = {path: c.n for path, c in top.live.items()}
        return _html(AROUND[around](Any(n=top.n, shape=shape, values=values)))

    assert page.__render__() == page.__render__()
    for _ in range(8):
        step, c = pick.random(), top.live[pick.choice(sorted(top.live))]
        if step < 0.2:
            around = pick.choice(list(AROUND))
            page = AROUND[around](top)
        elif step < 0.4 and c is top:
            c.fail = True
            for _ in range(2):
                with pytest.raises(ValueError):
                    _html(page)
            c.fail = False
        else:
            c.n += 1
            top.values[c.path] = c.n
        ids = [tag["id"] for tag in page.get(div) if "id" in tag.attributes]
        want = AROUND[around](Any(n=top.n, shape=shape, values={p: c.n for p, c in top.live.items()}))
        assert ids == [tag["id"] for tag in want.get(div) if "id" in tag.attributes], (shape, around)
        assert _html(page) == _html(page) == built_new(), (shape, around)
        assert page.__render__() == want.__render__() == page.__render__(), (shape, around)
