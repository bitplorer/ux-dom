"""The attributes of a channel control reach the browser as they were given."""

from __future__ import annotations

import json
from html.parser import HTMLParser

import pytest

from ux_dom.ui.channel_bridge import live_button

TRUST = {"note": """5" & <b>it's</b> &amp;"""}


def _button(html: str) -> dict[str, str | None]:
    found: list[dict[str, str | None]] = []

    class Reader(HTMLParser):  # decodes attribute values as a browser does
        def handle_starttag(self, tag, attrs):
            if tag == "button":
                found.append(dict(attrs))

    Reader().feed(html)
    assert len(found) == 1
    return found[0]


def test_values_come_back_as_they_were_given():
    got = _button(str(live_button("Pay", action="pay", trust=TRUST, target='[data-x="1"]')))
    assert json.loads(got["data-channel-args"]) == TRUST
    assert got["data-channel-target"] == '[data-x="1"]'


class _Host:
    """The part of a ``Channel`` that the bridge uses."""

    def control(self, action, *, trust, target):
        if action != "pay":
            raise KeyError(action)
        self.attrs = {"data-channel-action": action, "data-channel-args": json.dumps(trust),
                      "data-channel-cap": "signed", "data-channel-target": target}
        return self

    def as_dict(self):
        return self.attrs


def test_a_host_signs_the_control():
    got = _button(str(live_button("Pay", action="pay", trust=TRUST, target="#x", host=_Host())))
    assert got["data-channel-cap"] == "signed"
    assert json.loads(got["data-channel-args"]) == TRUST


def test_what_the_host_refuses_is_not_hidden():
    with pytest.raises(KeyError):
        live_button("Pay", action="unknown", host=_Host())
