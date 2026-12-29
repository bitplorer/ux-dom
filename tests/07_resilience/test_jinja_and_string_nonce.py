"""F-01, F-02: Jinja export never runs user text; string HTML gets no nonce."""

from __future__ import annotations

import html
import os
import random

import pytest

from ux_dom import Fragment, ReactiveComponent
from ux_dom.dom import a, comment, div, li, p, script, span, style
from ux_dom.dom.src.csstags import CSSClass, Keyframes
from ux_dom.dom.htmlelement import HTMLElement
from ux_dom.dom.src.dom_tag import dom_tag
from ux_dom.dom.src.html_string import defHTML
from ux_dom.dom.src.jinjatags import For, Var, render_jinja
from ux_dom.dom.src.utils import dom_text, raw
from ux_dom.dom.src.utils.dom_util import lazy
from ux_dom.plugins.csp import reset_nonce, set_nonce, stamp_nonce, stamp_tree
from ux_dom.response.serialize import prepare_html_body, to_html_bytes

XSS = "<img src=x onerror=alert(1)>"


def test_jinja_context_values_are_autoescaped():
    out = str(For("n in names", li(Var("n")))(names=[XSS]))
    assert "<img" not in out
    assert "&lt;img" in out


@pytest.mark.parametrize(
    "payload",
    [
        "{{ 7*7 }}",
        "{{ cycler.__init__.__globals__.os.getcwd() }}",
        "{% for x in [1,2] %}LOOP{% endfor %}",
        "{# hidden #}visible",
    ],
)
def test_user_text_in_tree_is_not_template_code(payload):
    out = str(render_jinja(div(p(payload), a("x", title=payload))))
    assert "49" not in out
    assert os.getcwd() not in out
    assert "LOOPLOOP" not in out
    assert html.unescape(out).count(payload) == 2


def test_var_attribute_still_renders():
    out = str(render_jinja(a("go", href=Var("link")), link="/next"))
    assert 'href="/next"' in out


def test_string_template_is_sandboxed():
    from jinja2.exceptions import SecurityError

    with pytest.raises(SecurityError):
        render_jinja("{{ cycler.__init__.__globals__.os.getcwd() }}")


def test_string_body_is_never_nonce_stamped():
    tok = set_nonce("N0NCE")
    try:
        body = "<p>Hello <script>alert(document.cookie)</script></p>"
        assert "nonce" not in prepare_html_body(body)
        assert b"nonce" not in to_html_bytes(body)
        assert stamp_tree(body, "N0NCE") == body
        assert stamp_nonce([body]) == [body]
    finally:
        reset_nonce(tok)


def test_tree_scripts_still_get_the_nonce():
    tok = set_nonce("N0NCE")
    try:
        assert b'nonce="N0NCE"' in to_html_bytes(div(script(src="/a.js")))
    finally:
        reset_nonce(tok)


def test_for_loop_whitespace_is_unchanged():
    out = str(For("n in ns", li(Var("n")))(ns=[1, 2]))
    assert out == "  <li>\n    1\n  </li>\n  <li>\n    2\n  </li>\n"


@pytest.mark.parametrize("payload", ["{{ 7*7", "x {# y", "{% if", "a}b", "c{d"])
def test_unbalanced_braces_render_as_text(payload):
    from ux_dom.dom.src.utils import dom_text

    out = str(render_jinja(div(p(payload), a("x", title=payload), dom_text(payload))))
    assert html.unescape(out).count(payload) == 3
    assert "{" not in out and "}" not in out


def test_escaped_text_node_is_data_but_raw_is_template():
    from ux_dom.dom.src.utils import raw

    out = str(render_jinja(div(dom_text("{{ 7*7 }}"), raw("{{ 6*7 }}"))))
    assert "49" not in out and "&#123;&#123; 7*7 &#125;&#125;" in out
    assert "42" in out


def test_dom_text_without_escaped_attribute_is_data():
    """Missing ``escaped`` fails closed: the node is text, not template code.

    Kills the default-False mutant: a node built without ``dom_text.__init__``
    (``__new__`` / copy / a subclass that skips it) has no ``escaped`` attribute.
    ``{{ 7*7 }}`` must render as entities, not ``49``.
    """

    class _BareText(dom_text):
        def __init__(self, text):
            self.text = text
            dom_tag.__init__(self)

    node = _BareText("{{ 7*7 }}")
    assert not hasattr(node, "escaped")
    out = str(render_jinja(div(node)))
    assert "49" not in out
    assert "&#123;&#123; 7*7 &#125;&#125;" in out


def test_pua_e000_e001_round_trip_in_user_text_and_context():
    """U+E000/U+E001 in user text and context values survive export unchanged."""
    plain = "A\ue000B\ue001C"
    mixed = "{\ue000}\ue001"
    out = str(render_jinja(div(p(plain), a("x", title=mixed), Var("v")), v=plain))
    decoded = html.unescape(out)
    assert decoded.count(plain) == 2
    assert decoded.count(mixed) == 1
    assert decoded.count("\ue000") == 3
    assert decoded.count("\ue001") == 3


def test_export_does_not_change_the_tree():
    from ux_dom.dom.src.utils import dom_text

    tree = div(p("{{ a }}"), dom_text("{b}"), a("x", title="{c}"))
    before = tree.__render__()
    render_jinja(tree)
    assert tree.__render__() == before
    assert "{{ a }}" in before and "{b}" in before and 'title="{c}"' in before


_ALPHABET = "{}%#<>&\"' =/abcXYZ019\u00e9\u4e2d\U0001f600"


def _random_texts(n=500, seed=1337):
    # Property test with a fixed seed (no extra test dependency).
    rng = random.Random(seed)
    for _ in range(n):
        yield "".join(rng.choice(_ALPHABET) for _ in range(rng.randint(1, 30))).strip()


def test_property_any_text_round_trips_through_jinja_export():
    for t in _random_texts():
        out = str(render_jinja(div(p(t), a("x", title=t))))
        assert "{" not in out and "}" not in out, t
        if t:
            assert html.unescape(out).count(t) >= 2, t


class _Named:
    def __str__(self):
        return "{{ 7*7 }}"


class _Rendered:
    def __str__(self):
        return str(p("{a}"))


class box(CSSClass):
    pass


class _Live(ReactiveComponent):
    def render(self):
        return div("{{ 7*7 }}", title="{{ 7*7 }}")


@pytest.mark.parametrize(
    "make",
    [
        lambda: div(x_data={"q": "{{ 7*7 }}"}),
        lambda: div(data_a=["{{ 7*7 }}"]),
        lambda: div(title=_Named()),
        lambda: div(**{"data-{{7*7}}": "x"}),
        lambda: div(**{"x{{7*7}}": None}),
        lambda: div(title=span("{{ 7*7 }}")),
        lambda: div(lazy(lambda: "{{ 7*7 }}")),
        lambda: div(lazy(lambda: _Named())),
        lambda: div(lazy(lambda: p("{{ 7*7 }}", title="{{ 7*7 }}"))),
        lambda: div(_Live()),
        lambda: comment("{{ 7*7 }}"),
        lambda: style(box(content="'{{ 7*7 }}'")),
        lambda: style(box("{{ 7*7 }}")),
        lambda: Fragment("<p>{{ 7*7 }}</p>"),
        lambda: HTMLElement("{{ 7*7 }}"),
        lambda: HTMLElement("<textarea>\n{{ 7*7 }}</textarea>"),
        lambda: div(*defHTML("<p title='{{ 7*7 }}'>&amp;{{ 7*7 }}</p>")),
        lambda: div(*defHTML("<style>p{content:'{{ 7*7 }}'}</style>", document=True)),
        lambda: For("n in ns", p("{{ 7*7 }}", x_data={"a": "{{ 7*7 }}"})),
    ],
)
def test_data_is_never_template_code_wherever_it_is_written(make):
    out = str(render_jinja(make(), ns=[1]))
    assert "49" not in out
    assert "7*7" in out


@pytest.mark.parametrize(
    "make",
    [
        lambda: div(lazy(lambda: str(p("{a}")))),
        lambda: div(title=span("{a}")),
        lambda: dom_tag(title=span("{a}")),
        lambda: div(title=_Rendered()),
        lambda: dom_tag(title=_Rendered()),
    ],
)
def test_text_that_a_value_renders_itself_is_unchanged(make):
    out = html.unescape(str(render_jinja(make())))
    assert out.count("{a}") == 1
    assert not set("\ue000\ue001\ue002") & set(out)


def test_a_nested_css_rule_is_written_once():
    class spin(Keyframes):
        pass

    assert "'{a}'" in str(render_jinja(style(spin(to={"content": "'{a}'"}))))


@pytest.mark.parametrize(
    "data", ["% print(7*7) %", "%print(7*7)", "# x #", "% set a=1 %}{{a", "{x", "}x", "x}", "{{x}}", "%", "#", "%%"]
)
@pytest.mark.parametrize(
    "make",
    [
        lambda d: style(box(d)),
        lambda d: style(box(dom_text(d))),
        lambda d: style(box(lazy(lambda: d))),
        lambda d: style(box(d, color="red")),
        lambda d: box(d),
        lambda d: div(raw("{"), d, raw("}")),
        lambda d: div(raw("{"), d, d, raw("}")),
    ],
)
@pytest.mark.parametrize("pretty", [True, False])
def test_data_beside_a_brace_of_the_template_stays_data(data, make, pretty, monkeypatch):
    render = dom_tag.__render__
    monkeypatch.setattr(dom_tag, "__render__", lambda self, *a, **k: render(self, pretty=pretty))
    assert data in html.unescape(str(render_jinja(make(data))))


def test_css_of_a_string_keeps_its_braces():
    css = "p{color:red}@media print{p{color:#000}}"
    (node,) = defHTML(f"<style>{css}</style>", document=True)
    assert css in str(render_jinja(div(node)))


def test_a_template_value_in_an_attribute_stays_live():
    out = str(render_jinja(a("go", title=Var("n"), x_data={"a": 1}), n="{x}"))
    assert 'title="{x}"' in out
