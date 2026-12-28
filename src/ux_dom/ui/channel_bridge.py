# Copyright (c) 2026 ux-dom
"""
Optional **ux-channel** bridge for the ux-dom UI kit.

Does **not** import ux_channel at module import time. Call helpers when channel
is installed; pure UI components work without it.

Patterns
--------
1. **Stamp region** — attach ``data-channel-id`` to any ux-dom tree for morph targets.
2. **live_button** — Button that carries action attrs, signed when a ``host`` is given.
3. **to_fragment** — coerce ux-dom nodes to HTML strings channel morph expects.
4. **public_form** — progressive form: Channel Intent when peer present, HTML POST
   when Channel is absent. No second protocol.

::

    from ux_dom.ui import Button, Card
    from ux_dom.ui.channel_bridge import stamp_region, channel_available

    card = stamp_region(Card(CardContent("Hi")), uid="Welcome:card")
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Optional

from ux_dom.dom.src.html_string import _sanitized_html

__all__ = [
    "channel_available",
    "stamp_region",
    "action_button_attrs",
    "to_fragment",
    "live_button",
    "public_form",
]


def channel_available() -> bool:
    try:
        import ux_channel  # noqa: F401

        return True
    except ImportError:
        return False


def to_fragment(node: Any) -> str:
    """Coerce ux-dom / str / ``__html__`` to an HTML string.

    A ``__html__`` value (``Markup``) is trusted and returned verbatim. A
    plain string is HTML and goes through the same allowlist sanitizer as
    ``defHTML``, in fragment mode; ``bytes`` are strict UTF-8 first. Tag
    trees and other ``__render__`` objects render as built. Anything else
    raises ``TypeError``.
    """
    if node is None:
        return ""
    # ``__html__`` first: MarkupSafe ``Markup`` is a ``str`` and is trusted.
    if callable(getattr(node, "__html__", None)):
        return str(node.__html__())  # type: ignore[misc]
    if isinstance(node, bytes):
        # Strict UTF-8, then the str path. Invalid UTF-8 raises.
        node = node.decode("utf-8")
    if isinstance(node, str):
        return _sanitized_html(node)
    # Render protocol (any ``__render__``, not only ux-dom tags): the result
    # is serialized output, as it is for a tag tree.
    if callable(getattr(node, "__render__", None)):
        return str(node.__render__())
    # No ``str(node)`` fallback: an arbitrary ``__str__`` would be live HTML.
    raise TypeError(
        "to_fragment cannot coerce %s; expected str, Markup, or a tag"
        % type(node).__name__
    )


def stamp_region(node: Any, *, uid: str, **data_attrs: str) -> Any:
    """
    Ensure the root element exposes ``data-channel-id`` for channel morph.

    Mutates kwargs on the outer tag when possible; otherwise wraps in a div.
    """
    from ux_dom.dom import div

    attrs = {"data-channel-id": uid}
    for k, v in data_attrs.items():
        key = k if k.startswith("data-") else f"data-{k.replace('_', '-')}"
        attrs[key] = v

    # Prefer wrapping — safe for any Component tree
    return div(node, **attrs)


def action_button_attrs(
    action: str,
    *,
    host: Any = None,
    trust: Optional[Mapping[str, Any]] = None,
    target: Optional[str] = None,
) -> dict[str, str]:
    """
    Return the unescaped HTML attrs of a channel action control, for ``**kwargs``.

    ``host`` (a ``Channel``) signs them. Without one there is no Cap: the markup
    renders, also without ux-channel, but a server that requires a Cap refuses the action.
    """
    if host is not None:
        return host.control(action, trust=trust, target=target).as_dict()
    out = {"data-channel-action": action}
    if trust is not None:
        out["data-channel-args"] = json.dumps(dict(trust), default=str)
    if target:
        out["data-channel-target"] = target
    return out


def live_button(
    *children: Any,
    action: str,
    host: Any = None,
    trust: Optional[Mapping[str, Any]] = None,
    target: Optional[str] = None,
    variant: str = "default",
    size: str = "md",
    **attrs: Any,
):
    """ux-dom ``Button`` with channel action attrs merged in."""
    from ux_dom.ui.button import Button

    ch_attrs = action_button_attrs(action, host=host, trust=trust, target=target)
    merged = {**ch_attrs, **attrs}
    return Button(*children, variant=variant, size=size, **merged)


def public_form(
    *children: Any,
    action: str,
    href: str | None = None,
    method: str = "post",
    target: str | None = None,
    className: str = "",
    **attrs: Any,
):
    """
    Progressive form for a public Action.

    Always a valid HTML ``<form method=post>`` that also carries the action
    attrs, without a Cap. No second protocol.
    """
    from ux_dom.dom import form
    from ux_dom.ui.tokens import cn

    form_action = href or f"/actions/{action}"
    extra = action_button_attrs(action, target=target)
    extra["data-progressive"] = "form"
    merged = {**extra, **attrs}
    return form(
        *children,
        action=form_action,
        method=method,
        **({"className": cn(className)} if className else {}),
        **merged,
    )
