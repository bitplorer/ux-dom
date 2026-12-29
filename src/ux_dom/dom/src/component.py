# Copyright (c) 2022 ux_dom
#
# This software is released under the MIT License.
# https://opensource.org/licenses/MIT

"""Component, Fragment, ReactiveComponent — application building blocks.

* Component: render() returns a DOM tree; dataclass fields supported.
* Fragment: invisible shell (render_tag=False); unique attrs applied once.
* ReactiveComponent: keeps its fields only; render() runs at every paint.

Concurrent mutate/serialize uses per-root locks via dom_tag paths.
See docs/guides/COMPONENTS.md and docs/guides/REACTIVE.md.
"""
from __future__ import annotations

import inspect
import json
import warnings
from dataclasses import dataclass, field, fields
from functools import lru_cache
from pathlib import Path
from textwrap import dedent
from typing import Iterable, Iterator, List, Union

from marko import convert as markdown

from ux_dom.dom.src import csstags, htmltags, jinjatags, svgtags
from ux_dom.dom.src.concurrency import multi_tree_lock
from ux_dom.dom.src.dom_tag import _export_text, dom_tag
from ux_dom.dom.src.html_string import defHTML
from ux_dom.dom.src.utils.dom_util import raw
from ux_dom.dom.src import ext as extension

__all__ = ["Component", "ReactiveComponent", "Fragment", "MergeClassAttribute"]


@lru_cache(maxsize=None)
def _render_declares_markdown(render) -> bool:
    """True when ``render`` declares a keyword-passable ``markdown`` parameter."""
    try:
        param = inspect.signature(render).parameters.get("markdown")
    except (TypeError, ValueError):
        return False
    return param is not None and param.kind in (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    )


def _markdown_converter(value, owner: str):
    """Resolve ``markdown=`` (when ``render`` does not take it) to a converter."""
    if value is None:
        return markdown
    convert = getattr(value, "convert", None)
    if callable(convert):
        return convert
    if callable(value):
        return value
    raise TypeError(
        f"{owner}(markdown=...) expects a Markdown converter (a callable or an "
        f"object with .convert) or None, got {type(value).__name__}; "
        f"{owner}.render() does not declare a `markdown` parameter to receive it"
    )



@dataclass
class Component(extension.Tags):
    """Composable UI unit: implement ``render`` and return a DOM tree.

    ``@dataclass`` subclasses are supported — field assignment runs, then
    ``render`` builds the tree (lazy init chain). Prefer explicit fields::

        @dataclass(eq=False)
        class Card(Component):
            title: str
            def render(self, title):
                return div(title)
    """

    left_delimiter = "<"
    right_delimiter = ">"
    css_tags = csstags
    svg_tags = svgtags
    html_tags = htmltags
    jinja_tags = jinjatags
    file_extension: str = field(init=False, default=".html")
    render_tag: bool = field(init=False, default=False)
    attributes: dict = field(init=False, default_factory=dict)
    children: List[Union[str, "dom_tag"]] = field(init=False, default_factory=list)
    parent: Union["dom_tag", None] = field(init=False, default=None)
    document: Union["dom_tag", None] = field(init=False, default=None)
    files_directory: Union[str, Path, None] = field(init=False, default=None)
    string_is_markdown: bool = field(init=False, default=False)

    # NOTE: do not key off id(cls) — CPython reuses ids after GC and would
    # skip wrapping a new dataclass Component (empty render under long suites).

    @staticmethod
    def _ensure_init_chain(cls: type) -> None:
        """Wrap dataclass-generated ``__init__`` so ``render`` still runs.

        ``@dataclass class X(Component)`` replaces ``Component.__init__`` after
        class creation, so chaining runs lazily on first instantiation.
        """
        if cls is Component:
            return
        # Already wrapped for *this* class object
        if getattr(cls.__dict__.get("__init__"), "_ux_dom_component_chained", False):
            return
        if getattr(cls.__init__, "_ux_dom_component_chained", False):  # type: ignore[misc]
            return
        orig = cls.__dict__.get("__init__")
        if orig is None or orig is Component.__init__:
            return

        component_init = Component.__init__

        def __init__(self, *args, **kwargs):
            orig(self, *args, **kwargs)
            try:
                entry = object.__getattribute__(self, "_entry")
            except AttributeError:
                entry = None
            try:
                children = object.__getattribute__(self, "children")
            except AttributeError:
                children = None
            if entry is not None or (children is not None and len(children) > 0):
                return
            field_kwargs = {}
            try:
                import dataclasses as _dc

                for f in _dc.fields(self):
                    if f.init:
                        try:
                            field_kwargs[f.name] = object.__getattribute__(self, f.name)
                        except AttributeError:
                            pass
            except (TypeError, Exception):
                pass
            component_init(self, **field_kwargs)

        __init__._ux_dom_component_chained = True  # type: ignore[attr-defined]
        cls.__init__ = __init__  # type: ignore[method-assign,misc]

    def __new__(cls, *args, **kwargs):
        Component._ensure_init_chain(cls)
        return super().__new__(cls)

    def __init__(self, *args, **kwargs):
        super(Component, self).__init__()
        self._start(args, kwargs)

    def _start(self, args, kwargs):
        self._attach(self._content(args, kwargs))

    def _content(self, args, kwargs):
        # Local converter only — never mutate module-global markdown.
        # markdown= goes to render() when render declares it; otherwise it is
        # the converter (callable / .convert / None), anything else raises.
        cls = type(self)
        if "markdown" in kwargs and not _render_declares_markdown(cls.render):
            md_convert = _markdown_converter(kwargs.pop("markdown"), cls.__name__)
        else:
            md_convert = markdown
        # first we get the child from the render method and sanitize it.
        child = self.render(*args, **kwargs)

        if child is None:
            raise ValueError(
                f"{self.__class__.__name__} `render` method must return a value."
            )

        if isinstance(child, str) and callable(getattr(child, "__html__", None)):
            # Trusted ``Markup``: verbatim, never parsed (ADR 0002).
            child = _string_child(child)

        elif isinstance(child, str):
            if self.string_is_markdown:
                child = md_convert(child)
            child = defHTML(child)

        elif isinstance(child, Path):
            string_is_markdown = child.suffix == ".md"
            child = self._from_file(child)
            if string_is_markdown:
                child = md_convert(child)
            # An author's HTML file may be a whole page, so it is the one
            # caller that opts into document mode. Strings never do.
            child = defHTML(child, document=not string_is_markdown)

        if isinstance(child, (list, tuple)) and len(child) == 1:
            child = child[0]
        return child

    def _attach(self, child):
        # commented and shifted __init__ below to the first line because then Fragment can
        # add *args and **kwargs on initialization inside render method
        # super(Component, self).__init__()

        if child is not self:
            children = list(_flat([child]))
            if any(isinstance(part, dict) for part in children):
                raise TypeError(
                    f"{type(self).__name__}.render() returned a dict of attributes, but a component "
                    "has no tag of its own. Put them on a tag that render() returns"
                )
            # Internal attach: a subclass method named ``add`` must not intercept init.
            Component._add(self, *children)

        self._entry = child if isinstance(child, dom_tag) else self

        # we perform checks on the _entry "after" the dom initialization because .get method
        # looks into children
        self.__checks__(self._entry)

    def __checks__(
        self, element: Union[dom_tag, extension.Tags]
    ) -> Union[dom_tag, extension.Tags]:  # noqa
        if self.render_tag:
            raise ValueError(f"{self.render_tag=} can not be true for Components")
        return element

    def _add(self, *args):
        """
        Adding tags to a component appends them to the render.
        """
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            return self._entry._add(*args)
        return super()._add(*args)

    def _set_attribute(self, key, value):
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            self._entry[key] = value  # an svg root has other names
        else:
            super(Component, self)._set_attribute(key, value)

    def _delete_attribute(self, key):
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            del self._entry[key]
        else:
            super(Component, self)._delete_attribute(key)

    def _find(self, tag=None, **kwargs):
        """Search this Component: match self + ``_entry``, then descendants.

        ``get`` is ``list(self._find(...))`` (sealed on ``dom_tag``), so the
        Component face lives here: ``parent.get(div)`` still finds a Component
        that renders a ``div``, and membership / MRO queries see the
        transparent root.
        """
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            if tag is None:
                tag = dom_tag
            attrs = [
                (self.clean_attribute(attr), value) for attr, value in kwargs.items()
            ]
            seen: set = set()
            # Match Component and/or its rendered root
            for matched in self._match_nodes(self, tag, attrs):
                if id(matched) not in seen:
                    seen.add(id(matched))
                    yield matched
            # Descend into the entry's children (entry itself already considered)
            for found in self._entry._find(tag, **kwargs):
                if id(found) not in seen:
                    seen.add(id(found))
                    yield found
            return
        yield from super(Component, self)._find(tag, **kwargs)

    def __contains__(self, item):
        """Own class/instance existence + subtree (see ``dom_tag``)."""
        return super().__contains__(item)

    def _root(self):
        """The tag that holds the attributes; before ``render()`` and in a group, the component."""
        try:
            entry = object.__getattribute__(self, "_entry")
        except AttributeError:
            return self
        return self if self.render_tag or not entry else entry

    def __getitem__(self, key):
        root = self._root()
        return super().__getitem__(key) if root is self else root[key]

    def __getattr__(self, name):
        root = self._root()
        return super().__getattr__(name) if root is self else root.__getattr__(name)

    def _clear(self):
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            self._entry._clear()
        else:
            super()._clear()

    def __len__(self):
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            return len(self._entry)
        return super().__len__()

    def __iter__(self):
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            return self._entry.__iter__()
        return super().__iter__()

    def __hash__(self) -> int:
        # **DON'T create** hash with self._entry that is hash(self._entry),
        # inside __exit__ stack frame has a 'set' of used tags. it uses
        # hash to check membership. if we use it like below the Component
        # classes will be skipped. SO PLEASE DON'T CHANGE IT. I wasted
        # 3 days for this simple issue with lots of head scratching.
        # if hasattr(self, "_entry") and self._entry is not self:
        #     return hash(self._entry)
        return super().__hash__()

    def __eq__(self, other) -> bool:
        if not self.render_tag and hasattr(self, "_entry") and self._entry is not self:
            # now check if the other isinstance of Component
            if (
                isinstance(other, Component)
                and not other.render_tag
                and hasattr(other, "_entry")
                and other._entry is not other
            ):
                return self._entry is other._entry
            return self._entry is other
        else:
            if (
                isinstance(other, Component)
                and not other.render_tag
                and hasattr(other, "_entry")
                and other._entry is not other
            ):
                return self is other._entry
            return self is other

    def to_dict(self, exclude=None) -> dict:
        """The component's own fields and their values."""
        exclude = exclude or [
            "file_extension",
            "render_tag",
            "children",
            "document",
            "parent",
            "attributes",
            "files_directory",
            "string_is_markdown",
        ]
        return {
            f.name: getattr(self, f.name)
            for f in fields(self)
            if f.name not in exclude and hasattr(self, f.name)
        }

    def render(self, *args, **kwargs) -> Union[dom_tag, extension.Tags, str]:  # noqa
        raise NotImplementedError(
            f"{self.__class__.__name__}.{self.render.__name__} method not implemented"
        )

    @classmethod
    def _from_file(cls, file_name: Union[str, Path]) -> str:
        file_location = None

        if isinstance(cls.files_directory, Path):
            if not cls.files_directory.exists():
                raise FileNotFoundError(f"file {cls.files_directory=} does not exists")

            if not cls.files_directory.is_dir():
                raise ValueError(f"{cls.files_directory=} is not a directory")

            file_location = cls.files_directory / file_name

        elif cls.files_directory:
            if not isinstance(cls.files_directory, str):
                raise ValueError(f"{cls.files_directory=} is not str")

            cls.files_directory = Path(cls.files_directory)

            if not cls.files_directory.exists():
                raise FileNotFoundError(f"file {cls.files_directory=} does not exists")

            if not cls.files_directory.is_dir():
                raise ValueError(f"{cls.files_directory=} is not a directory")

            file_location = cls.files_directory / file_name

        else:
            file_location = Path(file_name) if isinstance(file_name, str) else file_name

        if not file_location.exists():
            raise FileNotFoundError(f"{file_location} does not exists")

        if not file_location.is_file():
            raise ValueError(f"{file_location} is not a file")

        return file_location.read_text(encoding="utf-8")

    @classmethod
    def from_file(cls, file_name: Union[str, Path]) -> "Component":
        return cls(cls._from_file(file_name))

    def script(self, *args, **kwargs): ...

    def call(self, *args, **kwargs):
        """
        This is basically a placeholder for using websocket communications.
        All sorts of fun stuffs can happens here.
        :param args:
        :param kwargs:
        :return:
        """

        raise NotImplementedError(f"method: {self.call.__qualname__} not implemented")

    def __dir__(self) -> Iterable[str]:
        return sorted(iter(self.__dict__), key=lambda k: k)


def _string_child(arg: str):
    """A ``Markup`` (``__html__``) string is trusted; any other is sanitized."""
    html_method = getattr(arg, "__html__", None)
    if callable(html_method):
        return raw(str(html_method()))
    return defHTML(arg)


def _flat(args):
    """``args`` with every iterable that ``add()`` would read opened, once."""
    for arg in args:
        single = (str, bytes, bytearray, memoryview, dict, dom_tag, type)
        if isinstance(arg, single) or not hasattr(arg, "__iter__"):
            yield arg
        else:
            yield from _flat(arg)


def _tags(nodes, seen=None):
    """What ``nodes`` put into the HTML: tags, and each ``ReactiveComponent`` as itself."""
    for node in nodes:
        if not isinstance(node, (extension.Tags, dom_tag)):
            continue
        if not isinstance(node, Component) or isinstance(node, ReactiveComponent):
            yield node
            continue
        seen = set() if seen is None else seen  # two groups can be in each other
        if id(node) not in seen:
            seen.add(id(node))
            entry = getattr(node, "_entry", node)
            yield from _tags(node.children if entry is node else [entry], seen)


def _groups_around(node):
    """Each ``Fragment`` around ``node``, nearest first, and whether its ``id`` is for ``node``."""
    first, seen = True, set()  # two groups can be in each other
    while isinstance(parent := node.parent, Component) and id(parent) not in seen:
        seen.add(id(parent))
        first = first and next((c for c in parent.children if isinstance(c, dom_tag)), node) is node
        if isinstance(parent, Fragment):
            yield parent, first
        node = parent


def merge_x_data(owner, first, second):
    """Both ``x-data`` as one dict; ``second`` wins a key.

    Each is a dict or a JSON object as text. Anything else (``dropdown()``, ``{ open: false }``)
    cannot be merged and raises, unless the other one is missing or the same.
    """
    if second in (None, "") or first == second:
        return first
    both = []
    for data in (first, second):
        try:
            data = json.loads(data) if isinstance(data, str) else data
        except ValueError:
            pass
        both.append(data)
    if not all(isinstance(data, dict) for data in both):
        raise ValueError(
            f"{type(owner).__name__}: cannot merge x-data {first!r} with {second!r}. "
            "Write both as a dict or as a JSON object, or keep one x-data"
        )
    return both[0] | both[1]


class Fragment(Component):
    """Transparent group: renders children only, fans attributes onto them.

    Shared attrs (``class``, ``x-data``, ``@click``, …) apply to **each** child.
    Unique attrs (``id``) apply only to the **first** child — duplicating ``id``
    across siblings is invalid HTML and is intentionally avoided.
    """

    render_tag = False

    # Attributes that must not be fanned out to every child (invalid HTML / form bugs)
    _UNIQUE_CHILD_ATTRS = frozenset({"id"})

    def _add_attrs_to_child(
        self,
        child: Union[extension.Tags, dom_tag],
        *,
        apply_unique: bool = True,
    ):
        # A Component is not in the HTML itself: its tag gets the attributes, or each of its tags.
        for tag in _tags([child]):
            # A ReactiveComponent asks for them at every paint.
            if not isinstance(tag, ReactiveComponent):
                self._add_attrs_to_tag(tag, apply_unique=apply_unique)
            apply_unique = False

    def _add_attrs_to_tag(self, child, *, apply_unique: bool):
        # here we are adding safe_attributes because we need a way to bypass
        # escaping of attribute values for

        if hasattr(child, "safe_attributes"):
            child.safe_attributes.update(self.safe_attributes)

        for attr, value in self.attributes.items():
            # Multi-child fragments: only the first child may receive unique attrs
            # (duplicate id= is invalid HTML and breaks getElementById / labels).
            if not apply_unique and attr in self._UNIQUE_CHILD_ATTRS:
                continue
            # ===================================================================
            # --------------------------^ x-data section ------------------------
            # ===================================================================
            # merging x-data attr from Fragment class to child class
            if attr == "x-data" and child.attributes.get(attr, None):
                value = merge_x_data(self, child.attributes[attr], value)
            # ===================================================================
            # --------------------------$ x-data section ------------------------
            # ===================================================================

            # ===================================================================
            # --------------------------^ class section -------------------------
            # ===================================================================
            # merging class attr from Fragment class to child class
            if attr == "class" and child.attributes.get(attr, None):
                value = " ".join([child.attributes[attr], value])

            # ===================================================================
            # --------------------------$ class section -------------------------
            # ===================================================================

            # ===================================================================
            # --------------------------^ x-on @ event section ------------------
            # ===================================================================
            # merging event attr (starting with @) from Fragment class to child
            # class
            if attr.startswith("@") and child.attributes.get(attr, None):
                # remove indentation and any newlines from the child attribute value
                child_attr_value = " ".join(
                    map(lambda x: x.strip(), dedent(child.attributes[attr]).split("\n"))
                )

                value = "; ".join([child_attr_value, value])
            # ===================================================================
            # --------------------------$ x-on @ event section ------------------
            # ===================================================================

            # ===================================================================
            # --------------------------^ x-tansition section -------------------
            # ===================================================================
            # merging x-tansition from Fragment class to child class
            if attr.startswith("x-transition") and value is not False:
                # False removes x-transition; a boolean one (True / name=name) is bare
                if value is True or value == attr:
                    value = None
                child_value = child.attributes.get(attr, None)
                if child_value and child_value is not True and child_value != attr:
                    value = " ".join([child_value, value]) if value else child_value
            # ===================================================================
            # --------------------------^ x-tansition section -------------------
            # ===================================================================

            # ===================================================================
            # --------------------------^ x-bind : section ----------------------
            # ===================================================================
            if attr.startswith(":") and child.attributes.get(attr, None):
                warnings.warn(
                    message=f"{self.__class__.__name__} has not implemented merging attribute: x-bind"
                )

            child._set_attribute(*child.clean_pair(attr, value))

    def _add(self, *args):
        # First *tag* child may receive id=; further siblings get shared attrs only.
        apply_unique = not getattr(self, "_ux_dom_frag_unique_applied", False)
        children = list(_flat(args))
        for child in children:
            if isinstance(child, (extension.Tags, dom_tag)):
                self._add_attrs_to_child(child, apply_unique=apply_unique)
                for group, first in _groups_around(self):
                    group._add_attrs_to_child(child, apply_unique=first and apply_unique)
                if apply_unique:
                    object.__setattr__(self, "_ux_dom_frag_unique_applied", True)
                    apply_unique = False
        super()._add(*children)

    def render(self, *args, **kwargs):
        for name, value in kwargs.items():
            self[name] = value
        [
            self._add(_string_child(arg)) if isinstance(arg, str) else self._add(arg)
            for arg in args
        ]

        # for this component to behave as a fragment we must simply return self
        # Component class will take care of all the things itself.
        return self


class MergeClassAttribute(Fragment):
    """Merging the attributes with subcontexts via ux_dom.dom.src.dom_tag.attr

    Args:
        None:
    Usage:
        with MergeClassAttribute():
            attr(className=...)
            attr(className=...)
            div()
            ### this div receives all the attributes set via attr methods contexts
            ### but all the className kwargs are merged..

    """

    def _merge_class_attr(self, key, value):
        if key == "class" and self.attributes.get(key, None):
            value = " ".join([self.attributes[key], value])
        return key, value

    def _set_attribute(self, key, value):
        if key == "class":
            key, value = self._merge_class_attr(key, value)

        super()._set_attribute(key, value)


@dataclass(eq=False, init=False)
class ReactiveComponent(Component):
    """Component that calls ``render()`` at every paint, with its fields as they are then.

    Intended usage (dataclass fields are the state)::

        @dataclass(eq=False)
        class Counter(ReactiveComponent):
            count: int = 0

            def render(self, count=0):
                return div(str(count))

            def increment(self):
                self.count += 1

        c = Counter(count=1)
        c.increment()
        assert "2" in str(c)

    It keeps its fields only, no content: there is nothing to compare, to put back after an
    error, or to clean up. The tags of the last paint are there to be read. ``get()`` and ``in``
    call ``render()`` as well.
    """

    _content_at_paint = True

    def __post_init__(self, *args, **kwargs):
        if getattr(self, "_entry", None) is None:
            Component.__init__(self)

    def _start(self, args, kwargs):
        self._entry = self
        self._ux_dom_call = args, kwargs
        self._arguments()

    def _arguments(self):
        """What ``render()`` gets now: the fields, or without fields what the component got."""
        args, kwargs = self._ux_dom_call
        if state := self.to_dict():
            args, kwargs = (), {**kwargs, **state}
        for name, value in (*enumerate(args), *kwargs.items()):
            if isinstance(value, Iterator):
                raise TypeError(
                    f"{type(self).__name__}: {name} is a {type(value).__name__}, which can be read "
                    "once, but render() runs at every paint. Make it a tuple or a list"
                )
        return args, dict(kwargs)

    def _build(self) -> None:
        with _export_text(None):  # what ``render()`` renders itself is a plain result
            child = self._content(*self._arguments())
        dom_tag._clear(self)
        self._entry = self
        self._attach(child)

    # The next paint would be without what somebody adds or sets here.
    def _add(self, *args):
        if args:
            raise TypeError(
                f"{type(self).__name__} calls render() at every paint, so it takes no children from "
                "outside. Make them a field that render() puts into its tags"
            )

    def _set_attribute(self, key, value):
        raise TypeError(
            f"{type(self).__name__} calls render() at every paint, so {key!r} cannot be set or deleted "
            f"on it. Write {type(self).__name__} into a Fragment with this attribute, or make it a field"
        )

    __setitem__ = _set_attribute

    def _delete_attribute(self, key):
        self._set_attribute(key, None)

    __delitem__ = _delete_attribute

    def _find(self, tag=None, **kwargs):
        with multi_tree_lock(self):
            self._build()
        return super()._find(tag, **kwargs)

    def __contains__(self, item):
        with multi_tree_lock(self):
            self._build()
        return super().__contains__(item)

    def _matches(self, *args, **kwargs):
        with multi_tree_lock(self):
            self._build()
        return super()._matches(*args, **kwargs)

    def _render(
        self,
        sb,
        indent_level=1,
        indent_str="  ",
        pretty=True,
        _seen=None,
    ):
        with multi_tree_lock(self):
            self._build()
            own = [
                (tag, name, value)
                for tag in _tags(self.children)
                if not isinstance(tag, ReactiveComponent)
                for name in ("attributes", "safe_attributes")
                if (value := getattr(tag, name, None)) is not None  # text has no safe ones
            ]
            try:
                # For this paint only: render() may return the same tag again.
                for tag, name, value in own:
                    setattr(tag, name, dict(value))
                for group, first in _groups_around(self):
                    for child in self.children:
                        if isinstance(child, dom_tag):
                            group._add_attrs_to_child(child, apply_unique=first)
                            first = False
                return super()._render(sb, indent_level, indent_str, pretty, _seen=_seen)
            finally:
                for tag, name, value in own:
                    setattr(tag, name, value)
