"""``True`` and ``False`` are the texts "true" and "false" on the attributes that know them."""

from __future__ import annotations

import asyncio

import pytest

from ux_dom.dom import attr, defHTML, div, svg
from ux_dom.dom.src.component import Fragment
from ux_dom.elements import CharInput

NAMES = [
    "aria-expanded", "aria-hidden", "data-open", "contenteditable", "draggable", "spellcheck", "writingsuggestions",
]
VALUES = [(True, '="true"'), (False, '="false"'), ("mixed", '="mixed"'), ("", '=""')]


def _html(node):
    return node.__render__(pretty=False)


async def _streamed(node):
    return "".join([part async for part in node.__async_render__(pretty=False)])


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("value, text", [*VALUES, (None, None)], ids=repr)
def test_every_way_to_write_one(name, value, text):
    _every_way(name, value, text)


WORDS = {
    "translate": ("yes", "no"),
    **dict.fromkeys(["autocomplete", "autocapitalize", "autocorrect"], ("on", "off")),
    **dict.fromkeys(
        ["focusable", "hx-boost", "hx-push-url", "hx-replace-url", "hx-history", "hx-validate"], ("true", "false")
    ),
}


@pytest.mark.parametrize("name", WORDS)
@pytest.mark.parametrize("value", [True, False, None, "/a-text"])
def test_an_attribute_with_its_own_words(name, value):
    text = {True: WORDS[name][0], False: WORDS[name][1]}.get(value, value)
    _every_way(name, value, None if text is None else f'="{text}"')


def _every_way(name, value, text):
    want = "<div></div>" if text is None else f"<div {name}{text}></div>"
    key = name.replace("-", "_")
    assigned, added = div(**{key: "old"}), div()
    assigned[name] = value
    added.add({name: value})
    with div() as inside:
        attr(**{key: value})
    for node in (div(**{key: value}), div({name: value}), assigned, added, inside):
        assert _html(node) == want
        assert asyncio.run(_streamed(node)) == want
    assert _html(svg(**{key: value})) == want.replace("div", "svg")


@pytest.mark.parametrize("value, text", [(True, ' aria-hidden="true"'), (False, ' aria-hidden="false"'), (None, "")])
def test_a_fragment_passes_it_on(value, text):
    assert _html(Fragment(div(), aria_hidden=value)) == f"<div{text}></div>"


def test_parsed_html_keeps_its_text():
    text = '<div aria-hidden="" contenteditable="" data-a="false" draggable="true">x</div>'
    (tag,) = defHTML(text)
    assert _html(tag) == text


def test_the_other_attributes_are_as_before():
    node = div(hidden=True, x_cloak=True, hx_get=False)
    assert _html(node) == '<div hidden="hidden" x-cloak="x-cloak"></div>'


@pytest.mark.parametrize("value, text", [(None, ""), ("false", ' spellcheck="false"'), ("true", ' spellcheck="true"')])
def test_an_input_leaves_spell_check_out(value, text):
    assert _html(CharInput(name="n").render(name="n", spell_check=value)) == f'<input name="n"{text} type="text">'
