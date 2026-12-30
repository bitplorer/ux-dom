"""What a template writes into a checked attribute gets the check of a plain value."""

from __future__ import annotations

import html
import re

import pytest

from ux_dom.dom import a, animate, div, img, script, span, style, svg
from ux_dom.dom.src.dom_tag import dom_tag
from ux_dom.dom.src.jinjatags import For, If, Var, render_jinja
from ux_dom.dom.src.utils import dom_text, raw
from ux_dom.dom.src.utils.dom_util import (
    _URL_CHECKED,
    TEMPLATE_FILTERS,
    UNSAFE_URL,
    safe_attr_value,
)

VALUES = [
    "/next?a=1&b=2#c",
    "https://example.org/x",
    "//example.org/x",
    "javascript:x()",
    " java\nscript:x()",
    "data:text/html,x",
    "data:image/png;base64,AA==",
    "mailto:a@example.org",
    "vbscript:x",
    "/a?q={{ x }}&r={y}%",
    "a, javascript:x() 2x",
    "color:red",
    "background:url(javascript:x())",
    "\ue000\ue001\ue002\ue0023",
    "é \"'<>&amp;",
]


def _written(out, name):
    return html.unescape(re.search(rf'{re.escape(name)}="([^"]*)"', out)[1])


@pytest.mark.parametrize("base", [div, dom_tag])
@pytest.mark.parametrize("name", sorted(_URL_CHECKED))
def test_a_variable_gets_the_check_of_a_plain_value(name, base):
    for value in VALUES:
        out = str(render_jinja(base(**{name: Var("u")}), u=value))
        assert _written(out, name) == str(safe_attr_value(name, value)), value


@pytest.mark.parametrize("name", ["to", "from", "by", "values"])
def test_a_variable_on_an_animation_is_checked(name):
    out = str(render_jinja(svg(animate(**{name: Var("u")})), u="javascript:x()"))
    assert _written(out, name) == UNSAFE_URL
    assert _written(str(render_jinja(svg(animate(**{name: Var("u")})), u="0;1")), name) == "0;1"


@pytest.mark.parametrize(
    "value",
    [
        lambda: raw("{{ scheme }}:x()"),
        lambda: raw("java{{ rest }}:x()"),
        lambda: Var("u | safe"),
        lambda: If("u", Var("u")),
    ],
)
def test_the_whole_value_is_checked_however_it_is_put_together(value):
    out = str(render_jinja(a("x", href=value()), scheme="javascript", rest="script", u="javascript:x()"))
    assert UNSAFE_URL in out and "script:" not in out


def test_the_check_needs_nothing_from_the_author():
    rows = [{"url": "/a"}, {"url": "javascript:x()"}]
    out = str(render_jinja(For("r in rows", a(img(src=Var("r.url")), HREF=Var("r.url"))), rows=rows))
    assert out.count('"/a"') == 2 and out.count(UNSAFE_URL) == 2
    assert "script:" not in out


def test_a_trusted_value_cannot_leave_the_attribute():
    out = str(render_jinja(a("x", href=Var("u | safe")), u='/a" onclick="x()'))
    assert _written(out, "href") == '/a" onclick="x()'


def test_a_link_inside_an_attribute_and_other_attributes_still_work():
    assert "/a" in str(render_jinja(div(title=a("x", href=Var("u"))), u="/a"))
    assert 'title="javascript: the good parts"' in str(
        render_jinja(div(title=Var("t")), t="javascript: the good parts")
    )


def test_a_plain_render_has_no_filter():
    assert not any(name in str(a("x", href=Var("u"))) for name in TEMPLATE_FILTERS)


@pytest.mark.parametrize("wrap", [str, dom_text])
@pytest.mark.parametrize("tag", [script, style])
def test_braces_of_a_script_or_style_stay(tag, wrap):
    code = "a{b:{{ x }}} {% y %} {# z #}"
    for tree in (tag(wrap(code)), div(tag(wrap(code)), Var("n"))):
        assert code in str(render_jinja(tree, x="LIVE", n=1))


def test_a_template_value_in_a_script_stays_live():
    out = str(render_jinja(script("let n = {", raw("a: {{ n }}"), "}"), n=5))
    assert "a: 5" in out and out.count("{") == out.count("}") == 1


def test_text_outside_script_and_style_keeps_entities():
    assert "&#123;x&#125;" in str(render_jinja(span("{x}")))
