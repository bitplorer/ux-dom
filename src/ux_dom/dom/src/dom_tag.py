# Copyright (c) 2022 ux_dom
#
# This software is released under the MIT License.
# https://opensource.org/licenses/MIT


"""In-memory DOM node model: children, attributes, membership, serialize.

Surfaces as tag instances (div(...)) and __render__ / __async_render__.

Design: ContextVar parent stack for concurrent with-builders; per-root locks
from concurrency wrap mutate + serialize; membership is ownership-aware
(docs/internals/MEMBERSHIP.md). Private helpers are _prefixed.
"""
import copy

# pylint: disable=bad-indentation, bad-whitespace, missing-docstring
import numbers
import re
import typing

from ux_dom.dom.src.concurrency import multi_tree_lock, tree_lock_for
from collections import defaultdict, namedtuple
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from inspect import isbuiltin, isfunction, ismethod

__all__ = ["dom_string", "dom_tag", "get_current", "attr", "context_stack", "tree_lock_for", "multi_tree_lock"]


# Context stacks: ONE mechanism (ContextVar) for sync and async.
# Pipeline: sync with → __render__; async with → __async_render__.
# Build stack + request vars (CSP) both use ContextVar on the active Context/Task.

_WITH_STACK = ContextVar("ux_dom_dom_with_stack", default=None)


def _peek_with_stack():
    """Return the active stack list, or None if no with-frame is open.

    Does **not** create a stack (creating an empty list would be copied by
    reference into child asyncio Tasks and shared — classic ContextVar pitfall).
    """
    return _WITH_STACK.get()


def _get_with_stack():
    """Stack for the current Context; create a **new** list only when needed.

    If the current value is None **or** an empty list left over from a parent
    Context copy, allocate a fresh list so concurrent Tasks never share frames.
    """
    stack = _WITH_STACK.get()
    if not stack:  # None or []
        stack = []
        _WITH_STACK.set(stack)
    return stack


@contextmanager
def detached_build():
    """Build nodes that join no open ``with`` frame (the caller attaches them).

    The string parser builds its subtree bottom-up under this, so each node
    it attaches to is still a root and ``multi_tree_lock`` finds it at once.
    """
    token = _WITH_STACK.set(None)
    try:
        yield
    finally:
        _WITH_STACK.reset(token)


def _clear_with_stack_if_empty():
    stack = _WITH_STACK.get()
    if stack is not None and len(stack) == 0:
        _WITH_STACK.set(None)


def context_stack():
    """Copy of active build frames (empty if no with/async with)."""
    stack = _WITH_STACK.get()
    return list(stack) if stack else []


class dom_string(str):
    pass


# Per-render memo for ``htmltags._parsed_namespace``: id -> record (which
# holds the node, so its id cannot be reused while the render runs).
_NAMESPACE_MEMO: ContextVar = ContextVar("ux_dom_namespace_memo", default=None)

# ``render_jinja`` sets it: ``(text, live, raw_text) -> text``, applied to all
# text a render writes. ``live`` text is template code, the rest is data;
# ``raw_text`` is data in ``<style>`` / ``<script>``, where no entity is decoded.
_EXPORT_TEXT: ContextVar = ContextVar("ux_dom_export_text", default=None)


def _for_export(text, live=False, raw_text=False):
    change = _EXPORT_TEXT.get()
    return text if change is None else change(text, live, raw_text)


@contextmanager
def _export_text(change):
    token = _EXPORT_TEXT.set(change)
    try:
        yield
    finally:
        _EXPORT_TEXT.reset(token)


def _export_value(value, make, raw_text=False):
    """``make(value)`` as data. A tag (``href=Var("link")``) has exported its own text."""
    if isinstance(value, dom_tag) or _EXPORT_TEXT.get() is None:
        return make(value)
    with _export_text(None):  # what the value renders itself is a plain result
        text = make(value)
    return _for_export(text, raw_text=raw_text)


def _export_attr(attribute, value, tag, make):
    """``make(value)`` for an attribute. A template value of a checked attribute
    gets the filter that checks what the template writes there."""
    if isinstance(value, dom_tag) and _EXPORT_TEXT.get() is not None:
        checked = template_filter(attribute, tag)
        if checked:
            text = escape(str(value), True)
            return "{%% filter %s %%}%s{%% endfilter %%}" % (checked, text)
    return _export_value(value, make)


_SURROGATE = re.compile("[\ud800-\udfff]")


def _encodable(text):
    """``text`` as UTF-8 can carry it: a lone surrogate is U+FFFD, as in a browser."""
    return text if text.isascii() else _SURROGATE.sub("\ufffd", text)


class dom_tag(object):
    is_single = False  # Tag does not require matching end tag (ex. <hr/>)
    is_pretty = True  # False renders the subtree flat. Raw text, <pre>,
    # <option> and <ruby> bodies are flat by tag name (``ext._FLAT_BODIES``).
    is_inline = False
    # HTML boolean attributes this tag governs (#122): dom_util.BOOLEAN_ATTRIBUTES,
    # set below the class (dom_util imports this module). Foreign tags clear it.
    boolean_attributes: typing.FrozenSet[str] = frozenset()
    # Raw text element name ("script" / "style"): string children are stored
    # verbatim (no HTML escaping); end-tag breakouts are neutralized at render
    # time over the joined body (see htmltags._RawTextElement).
    raw_text: typing.Optional[str] = None

    #: Public DOM query API, sealed. Library internals never call these:
    #: they query via ``_find`` / ``_matches`` (and attach via ``_add``), so
    #: the internal walk is safe either way. The seal protects *callers*:
    #: ``node.get(...)`` / ``node.matches(...)`` are the documented query
    #: surface of every tag (ux-compose and tests query trees through them),
    #: and a route-style ``get`` classmethod or a ``matches`` field silently
    #: replacing it returns wrong answers instead of failing. So a subclass
    #: whose MRO resolves either name anywhere but ``dom_tag`` (own method,
    #: classmethod, staticmethod, plain attribute, or a mixin earlier in the
    #: MRO) is rejected at class creation. To customize queries, override
    #: ``_find`` / ``_matches``. Every other public name (``add``, ``clear``,
    #: ``remove``, ...) is free for user methods and actions.
    _SEALED_DOM_API = ("get", "matches")

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        where = f"{cls.__module__}.{cls.__qualname__}"
        for name in dom_tag._SEALED_DOM_API:
            owner = next(k for k in cls.__mro__ if name in vars(k))
            if owner is dom_tag:
                continue
            kind = type(vars(owner)[name]).__name__
            via = "" if owner is cls else f" (inherited from {owner.__qualname__})"
            raise TypeError(
                f"{where} defines {name!r} ({kind}){via}, which would shadow "
                f"the DOM query method dom_tag.{name}(). Rename it (e.g. "
                f"'{name}_view' or 'on_{name}'); to customize tree queries "
                f"override '_find' / '_matches'."
            )

    def __new__(_cls, *args, **kwargs):
        """
        Check if bare tag is being used as a decorator
        (called with a single function arg).
        decorate the function and return
        """
        if (
            len(args) == 1
            and isinstance(args[0], Callable)
            and not isinstance(args[0], dom_tag)
            and not kwargs
        ):
            wrapped = args[0]

            @wraps(wrapped)
            def f(*args, **kwargs):
                with _cls() as _tag:
                    return wrapped(*args, **kwargs) or _tag

            return f
        return object.__new__(_cls)

    def __init__(self, *args, **kwargs):
        """
        Creates a new tag. Child tags should be passed as arguments and attributes
        should be passed as keyword arguments.

        There is a non-rendering attribute which controls how the tag renders:

        * `__inline` - Boolean value. If True renders all children tags on the same
                       line.
        """

        self.attributes = {}
        # Tree model is list-backed (mutable DOM). Serialize streams *tokens*
        # lazily; membership must not re-materialize full match lists — see
        # ``_find`` / ``__contains__``.
        self.children: typing.List[typing.Union[str, dom_tag]] = []
        self.parent = None
        self.document = None

        # Does not insert newlines on all children if True (recursive attribute)
        self.is_inline = kwargs.pop("__inline", self.is_inline)
        self.is_pretty = kwargs.pop("__pretty", self.is_pretty)

        # Add child elements
        if args:
            self._add(*args)

        for attr, value in kwargs.items():
            self._set_attribute(*type(self).clean_pair(attr, value))

        # this is where the this class instance is added to the parent context via _add_to_context
        self._ctx: typing.Optional[dom_tag.frame] = None
        self._add_to_ctx()

    # context manager frames live in ContextVar ``_WITH_STACK`` (sync + async).
    frame = namedtuple("frame", ["tag", "items", "used"])
    # ContextVar owns the open-tag stack; this map is unused.
    _with_contexts: typing.DefaultDict = defaultdict(list)

    def _add_to_ctx(self):
        """Attach this node to the innermost active with / async with frame."""
        stack = _peek_with_stack()
        if stack:
            self._ctx = stack[-1]
            stack[-1].items.append(self)

    def __enter__(self):
        """Push construction frame (sync ``with``) — ContextVar stack.

        Build phase only. Pair with ``__render__`` for sync serialize.
        """
        stack = _get_with_stack()
        stack.append(dom_tag.frame(self, [], set()))
        return self

    def __exit__(self, type, value, traceback):
        """Pop construction frame and adopt unused children."""
        stack = _get_with_stack()
        if not stack:
            return None
        frame = stack.pop()
        for item in frame.items:
            if item in frame.used:
                continue
            self._add(item)
        _clear_with_stack_if_empty()
        return None

    async def __aenter__(self):
        """Push construction frame (async ``async with``) — same ContextVar.

        asyncio gives each Task its own Context, so concurrent builders isolate.
        Build only — pair with ``__async_render__`` after the tree exists.
        """
        import asyncio

        await asyncio.sleep(0)
        return self.__enter__()

    async def __aexit__(self, type, value, traceback):
        """Pop construction frame (async ``async with``)."""
        import asyncio

        result = self.__exit__(type, value, traceback)
        await asyncio.sleep(0)
        return result

    def __call__(self, func):
        """
        tag instance is being used as a decorator.
        wrap func to make a copy of this tag
        """
        # remove decorator from its context so it doesn't
        # get added in where it was defined
        if self._ctx:
            self._ctx.used.add(self)

        @wraps(func)
        def f(*args, **kwargs):
            tag = copy.deepcopy(self)
            tag._add_to_ctx()
            with tag:
                return func(*args, **kwargs) or tag

        return f

    def _set_attribute(self, key, value):
        """
        Add or update the value of an attribute, or replace a child by index.

        Thread-safe: holds the tree root lock (and the previous parent's lock
        when re-parenting a node by index).
        """
        extra = []
        if isinstance(key, int):
            items = value if isinstance(value, (list, tuple)) else (value,)
            for item in items:
                if isinstance(item, dom_tag):
                    prev = getattr(item, "parent", None)
                    if prev is not None and prev is not self:
                        extra.append(prev)
        with multi_tree_lock(self, *extra):
            self._set_attribute_unlocked(key, value)

    def _set_attribute_unlocked(self, key, value):
        if isinstance(key, int) and not isinstance(value, dom_tag):
            if value is None or isinstance(value, (bool, dict)):
                raise TypeError(
                    "cannot set child %d to %s; expected str, Markup, a tag, "
                    "or a sequence of them" % (key, type(value).__name__)
                )
            # Same escape / sanitize / bytes rules as add(): splice the child
            # out and add() the value in its place. A list / tuple adds each
            # element; a dom_string is escaped, as add() escapes it.
            index = range(len(self.children))[key]
            old = self.children[index]
            tail = self.children[index + 1 :]
            del self.children[index:]
            try:
                self._add_unlocked(value)
            except BaseException:
                del self.children[index:]
                self.children.append(old)
                raise
            finally:
                self.children.extend(tail)
            if isinstance(old, dom_tag) and getattr(old, "parent", None) is self:
                if old not in self.children:
                    old.parent = None
            return
        if isinstance(key, int):
            old = self.children[key]
            if isinstance(old, dom_tag) and getattr(old, "parent", None) is self:
                old.parent = None
            if isinstance(value, dom_tag):
                prev = getattr(value, "parent", None)
                if prev is not None and prev is not self:
                    try:
                        prev.children.remove(value)
                    except ValueError:
                        pass
                value.parent = self
                value._setdocument(self.document)
            self.children[key] = value
        elif isinstance(key, str):
            if isfunction(value) or ismethod(value) or isbuiltin(value):
                raise TypeError(
                    "%s: an attribute cannot be a function, got %s"
                    % (key, getattr(value, "__qualname__", value))
                )
            if key.lower() in self.boolean_attributes:
                value = boolean_attr_value(key, value)
            elif words := true_false_words(key):
                if value is None:
                    self.attributes.pop(key, None)
                    return
                if isinstance(value, bool):
                    value = words[not value]
            self.attributes[key] = value
        else:
            raise TypeError(
                "Only integer and string types are valid for assigning "
                "child tags and attributes, respectively."
            )

    def __setitem__(self, key, value):
        """``tag["data_x"] = 1`` writes what ``div(data_x=1)`` writes; an integer replaces a child."""
        if isinstance(key, str):
            key, value = self.clean_pair(key, value)
        self._set_attribute(key, value)

    def _delete_attribute(self, key):
        with multi_tree_lock(self):
            self._delete_attribute_unlocked(key)

    def _delete_attribute_unlocked(self, key):
        if isinstance(key, int):
            removed = self.children[key : key + 1]
            del self.children[key : key + 1]
            for obj in removed:
                if isinstance(obj, dom_tag) and getattr(obj, "parent", None) is self:
                    obj.parent = None
        else:
            del self.attributes[key]

    def __delitem__(self, key):
        self._delete_attribute(self.clean_attribute(key) if isinstance(key, str) else key)

    def _setdocument(self, doc):
        """
        Creates a reference to the parent document to allow for partial-tree
        validation.
        """
        with multi_tree_lock(self):
            self._setdocument_unlocked(doc)

    def _setdocument_unlocked(self, doc):
        # assume that a document is correct in the subtree; unlocked (same
        # root) and on an explicit stack, so depth costs no Python frames
        stack = [self]
        while stack:
            node = stack.pop()
            if node.document != doc:
                node.document = doc
                stack.extend(c for c in node if isinstance(c, dom_tag))

    def add(self, *args):
        """Add child tags / strings. Public alias of :meth:`_add`.

        Library internals (constructor args, ``with`` exit, ``+=``, Component
        delegation, document assembly) call :meth:`_add` directly, so a
        subclass method named ``add`` (e.g. a channel ``@action``) never
        hijacks child attachment. Overriding ``add`` therefore affects only
        explicit ``.add()`` calls; override ``_add`` to customize attachment.
        """
        return self._add(*args)

    def _add(self, *args):
        """
        Add new child tags (internal attach path; see :meth:`add`).

        Thread-safe: holds this tree's root lock and any previous parents when
        re-parenting nodes (ordered multi-lock).
        """
        # Only prior parents need cross-tree locks. Orphan children share this
        # tree's lock once attached; locking them as separate roots raced with GC
        # and inflated the lock map under load.
        #
        # Only scan concrete sequences for extras — never generators (one-shot
        # iterators must remain intact for ``_add_unlocked``).
        extras = []
        for obj in args:
            if isinstance(obj, dom_tag):
                prev = getattr(obj, "parent", None)
                if prev is not None and prev is not self:
                    extras.append(prev)
            elif isinstance(obj, (list, tuple)):
                for sub in obj:
                    if isinstance(sub, dom_tag):
                        prev = getattr(sub, "parent", None)
                        if prev is not None and prev is not self:
                            extras.append(prev)
        with multi_tree_lock(self, *extras):
            return self._add_unlocked(*args)

    def _add_unlocked(self, *args):
        for obj in args:
            if obj is None or obj is False:
                # Conditional children (React/Vue-style): skip None / False
                continue
            if obj is True:
                # Bare True is never meaningful DOM content
                continue
            if isinstance(obj, bytes):
                # Strict UTF-8, then the str path. Invalid UTF-8 raises.
                obj = obj.decode("utf-8")
            elif isinstance(obj, (bytearray, memoryview)):
                # Iterable: falling through would spell them out as integers.
                raise TypeError(
                    "cannot add %s as a child; expected str, Markup, or a tag"
                    % type(obj).__name__
                )
            if isinstance(obj, numbers.Number):
                # Convert to string so we fall into next if block
                obj = str(obj)

            if isinstance(obj, str):
                # Raw text elements (<script>, <style>): the browser never
                # entity-decodes their content, so escaping would corrupt JS/CSS.
                # Breakouts are neutralized at render time, over the joined body.
                if not type(self).raw_text:
                    obj = escape(obj)

                # we are wrapping str into dom_string because when we use .get method we may
                # for some reason want to get the parent of the string values in children,
                # natively its not possible so we wrap str in dom_string and set self as parent

                obj = dom_string(obj) if not isinstance(obj, dom_string) else obj
                obj.parent = self

                self.children.append(obj)

            elif isinstance(obj, dom_tag):
                stack = _peek_with_stack() or []
                for s in stack:
                    s.used.add(obj)

                # Single parent ownership: detach from previous parent if any.
                # Prevents the same node living under two trees (latent corruption).
                prev = getattr(obj, "parent", None)
                if prev is not None and prev is not self:
                    try:
                        prev.children.remove(obj)
                    except ValueError:
                        pass
                # Only a node whose parent is this one can be a child already
                # (single ownership), so the O(children) scan is skipped for a
                # new node: adding n children stays linear (#125).
                if prev is self and obj in self.children:
                    # already a direct child — keep single entry, refresh parent/doc
                    obj.parent = self
                    obj._setdocument(self.document)
                    continue

                self.children.append(obj)
                obj.parent = self
                obj._setdocument(self.document)

            elif isinstance(obj, dict):
                # Data (a JSON body, a form) must never become attributes.
                raise TypeError(
                    "cannot add dict as a child; pass attributes as keywords: "
                    "%s(**attributes)" % type(self).__name__
                )

            elif hasattr(obj, "__iter__"):
                if not isinstance(obj, type):
                    for subobj in obj:
                        self._add_unlocked(subobj)

            else:  # wtf is it?
                raise ValueError(self.__class__, "%r not a tag or string." % obj)

        if len(args) == 1:
            return args[0]

        return args

    def _remove(self, obj):
        with multi_tree_lock(self):
            self.children.remove(obj)
            if isinstance(obj, dom_tag) and getattr(obj, "parent", None) is self:
                obj.parent = None

    def _clear(self):
        with multi_tree_lock(self):
            self._clear_unlocked()

    def _clear_unlocked(self):
        for i in self.children:
            if isinstance(i, dom_tag) and i.parent is self:
                i.parent = None
        self.children = []

    def _replace_children(self, *args):
        """Atomically replace all children (clear + add under one tree lock).

        Prefer this over ``_clear()`` then ``_add()`` when concurrent renderers
        must never observe an empty intermediate tree.
        """
        extras = []
        for obj in args:
            if isinstance(obj, dom_tag):
                prev = getattr(obj, "parent", None)
                if prev is not None and prev is not self:
                    extras.append(prev)
            elif isinstance(obj, (list, tuple)):
                for sub in obj:
                    if isinstance(sub, dom_tag):
                        prev = getattr(sub, "parent", None)
                        if prev is not None and prev is not self:
                            extras.append(prev)
        with multi_tree_lock(self, *extras):
            self._clear_unlocked()
            if args:
                return self._add_unlocked(*args)
            return args

    @staticmethod
    def _attr_matches(node, attrs):
        """Attribute filter for ``get``.

        * ``value is None`` → presence only (``attr in attributes``), so empty
          string / ``0`` / ``False`` stored values still count as present.
        * otherwise → equality on the cleaned attribute name.
        """
        if not attrs:
            return True
        if not hasattr(node, "attributes"):
            return False
        for attribute, value in attrs:
            if value is None:
                if attribute not in node.attributes:
                    return False
            elif node.attributes.get(attribute) != value:
                return False
        return True

    @staticmethod
    def _type_matches(node, tag):
        """Type / name match for one node (no recursion)."""
        if isinstance(tag, str):
            return type(node).__name__ == tag
        if isinstance(tag, type):
            return isinstance(node, tag)
        return False

    def _match_nodes(self, node, tag, attrs):
        """Yield ``node`` (and Component ``_entry`` if distinct) when they match.

        Components are transparent: a ``Card`` that renders a ``div`` must be
        findable as both ``Card`` and ``div`` under MRO / type queries.
        """
        if not isinstance(node, dom_tag):
            return
        candidates = [node]
        entry = getattr(node, "_entry", None)
        # Use identity (``is``) — Component.__eq__ treats Component == _entry
        # as True, which would skip appending the entry to candidates.
        if entry is not None and entry is not node and isinstance(entry, dom_tag):
            candidates.append(entry)

        if isinstance(tag, (str, type)) or tag is None:
            type_tag = dom_tag if tag is None else tag
            for cand in candidates:
                if self._type_matches(cand, type_tag) and self._attr_matches(
                    cand, attrs
                ):
                    yield cand
        elif isinstance(tag, dom_tag):
            for cand in candidates:
                # Identity first; optional **attrs still filter the candidate
                if cand is tag and self._attr_matches(cand, attrs):
                    yield cand

    def _find(self, tag=None, **kwargs):
        """Yield matches depth-first (lazy) — no intermediate full lists.

        Prefer this for existence / first-hit. ``get`` is ``list(self._find(...))``.
        The walk keeps its own stack, so tree depth costs no Python frames
        (#125); a child with its own ``_find`` (a Component) runs that.
        """
        if tag is None:
            tag = dom_tag

        seen: set = set()
        expanded: set = set()  # a parent cycle is walked once, not forever
        # Frame: [children left, attrs as that node's class cleans them].
        stack = [[iter(object.__getattribute__(self, "children")), self._clean_attrs(kwargs)]]
        while stack:
            child = next(stack[-1][0], stack)  # ``stack`` marks the end
            if child is stack:
                stack.pop()
                continue
            attrs = stack[-1][1]
            found_inside = None
            if (
                isinstance(child, dom_tag)
                and id(child) not in expanded
                and type(child)._find is not dom_tag._find
            ):
                # Called before the match: a ReactiveComponent gets its tags here.
                found_inside = child._find(tag, **kwargs)
            for matched in self._match_nodes(child, tag, attrs):
                if id(matched) not in seen:
                    seen.add(id(matched))
                    yield matched
            if not isinstance(child, dom_tag) or id(child) in expanded:
                continue
            expanded.add(id(child))
            if found_inside is not None:
                for found in found_inside:
                    if id(found) not in seen:
                        seen.add(id(found))
                        yield found
                continue
            grandchildren = object.__getattribute__(child, "children")
            stack.append([iter(grandchildren), child._clean_attrs(kwargs)])

    def _clean_attrs(self, kwargs):
        return [(self.clean_attribute(attr), value) for attr, value in kwargs.items()]

    def get(self, tag=None, **kwargs):
        """Find nodes matching ``tag``/attrs: **own root + entire subtree**.

        Returns a **list** (materialized). For membership / first hit only,
        use ``item in node`` or ``next(node._find(...), None)`` so the walk
        can stop early without building the full result list.

        Unlike ``matches`` (own-only), ``get`` returns every match starting
        from this node's transparent surface (self + Component ``_entry``)
        then all descendants.

        ``tag`` may be class, name string, or **instance** (identity search).

        Consistent pattern::

            c = Card()
            child = ...

            c.get(Card)                   # [c]
            c.get(div)                    # [c._entry]   (and nested divs)
            c.get(span)                   # [title span, ...]
            c.get(id="title")             # [title span]
            c.get(child)                  # [child] if child is under c
            child in c                    # existence only (lazy, short-circuit)
        """
        return list(self._find(tag, **kwargs))

    def __getitem__(self, key):
        """
        Returns the stored value of the specified attribute or child
        (if it exists).
        """
        if isinstance(key, int):
            # Children are accessed using integers
            try:
                return object.__getattribute__(self, "children")[key]
            except KeyError:
                raise IndexError('Child with index "%s" does not exist.' % key)
        elif isinstance(key, str):
            # Attributes are accessed using strings
            return self.__getattr__(self.clean_attribute(key))
        else:
            raise TypeError(
                "Only integer and string types are valid for accessing "
                "child tags and attributes, respectively."
            )

    def __getattr__(self, name):
        # The name as it is: Python asks here for ``_entry`` or ``__html__`` too.
        try:
            return object.__getattribute__(self, "attributes")[name]
        except KeyError:
            raise AttributeError('Attribute "%s" does not exist.' % name)

    def _tagname(self):
        """The element name: an instance or class ``tagname``, else the class
        name. Never an HTML attribute: ``__getattr__`` falls back to
        ``attributes``, so ``getattr(self, "tagname")`` would let
        ``div(tagname=...)`` or ``{"tagname": ...}`` rename the element."""
        try:
            return object.__getattribute__(self, "tagname")
        except AttributeError:
            return type(self).__name__

    def __len__(self):
        """
        Number of child elements.
        """
        return len(self.children)

    def __bool__(self):
        """Node **object** existence — always True.

        A tag instance is a real DOM node even with zero children. Do **not**
        use ``if node`` / ``bool(node)`` to test for children or class
        membership; use::

            if node.matches(div):     # this node is a div (own / MRO)
            if div in node:           # class exists here or in descendants
            if child in node:         # instance exists here or in descendants
            if len(node):             # has children
        """
        return True

    def __iter__(self):
        """
        Iterates over child elements.
        """
        return self.children.__iter__()

    def matches(self, tag=None, **kwargs):
        """Own-scope match (this node + Component ``_entry``); see :meth:`_matches`.

        Public query API — sealed: subclasses may not redefine it (see
        ``__init_subclass__``). Internals call :meth:`_matches`.
        """
        return self._matches(tag, **kwargs)

    def _matches(self, tag=None, **kwargs):
        """Scope: **this node only** (plus Component transparent ``_entry``).

        Definition
        ----------
        ``node.matches(tag, **attrs)`` is True iff **at least one** of the
        *candidate faces* of ``node`` satisfies the query. Candidates are:

        1. ``node`` itself
        2. ``node._entry`` if it exists, is a ``dom_tag``, and is not ``node``
           (Component transparency — DOM face of a Component)

        No child, grandchild, or other descendant is ever considered.
        That is the entire scope boundary.

        Query forms
        -----------
        * **class** — ``isinstance(candidate, tag)`` (MRO)
        * **name str** — ``type(candidate).__name__ == tag``
        * **instance** — ``candidate is tag`` (identity, not ``==``)
        * **attrs only** — ``tag is None`` and ``**kwargs``; any candidate
          whose cleaned attributes match
        * **no args** — ``matches()`` → True (node object exists; like
          ``bool(node)``)

        Optional ``**attrs`` always filter candidates (presence if value is
        ``None``, else equality). Applied after class/name/identity.

        Out of scope (use other APIs)
        -----------------------------
        * Descendants → ``get`` / ``in``
        * Child instance under a Component → ``child in card`` or
          ``card.get(child)``, **not** ``card.matches(child)``

        Examples::

            c = Card()                 # faces: Card, _entry div#card-root
            child = c.get(id="title")[0]

            c.matches(Card)            # True  face 1
            c.matches(div)             # True  face 2
            c.matches(c)               # True  identity face 1
            c.matches(c._entry)        # True  identity face 2
            c.matches(span)            # False neither face is span
            c.matches(child)           # False child is not a face of c
            c.matches(div, id="card-root")   # True
            c.matches(c._entry, id="nope")   # False (attrs fail)
            child.matches(span)        # True  ask the child (its own scope)
        """
        if tag is None and not kwargs:
            # No criteria → the node itself exists (same idea as __bool__)
            return True
        type_tag = dom_tag if tag is None else tag
        attrs = [(self.clean_attribute(attr), value) for attr, value in kwargs.items()]
        for _ in self._match_nodes(self, type_tag, attrs):
            return True
        return False

    def __contains__(self, item):
        """``item in node`` ≡ own match **or** a hit under the subtree.

        Short-circuits on the first match — does **not** build a full
        ``get()`` list (memory-safe for large trees)::

            child in Card()     # True if child is Card, Card._entry, or under it
            span in Card()      # True if Card/entry is span OR any descendant is

        Equivalent::

            child in node  ⇔  next(node._find(child), None) is not None
            # after own-instance / own-face fast paths
        """
        # --- own existence (instance or class / name) ---
        if isinstance(item, dom_tag):
            if item is self:
                return True
            entry = getattr(self, "_entry", None)
            if entry is not None and item is entry:
                return True
        if isinstance(item, (str, type, dom_tag)):
            if any(self._match_nodes(self, item, [])):
                return True
        elif item is None:
            return False
        else:
            return False

        # --- descendant existence (lazy; stop at first hit) ---
        for _ in self._find(item):
            return True
        return False

    def __iadd__(self, obj):
        """
        Reflexive binary addition simply adds tag as a child.
        """
        self._add(obj)
        return self

    # The string representation is the same as __render__()
    def __str__(self):
        return self.__render__()

    def __render__(self, indent="  ", pretty=True):
        """Phase **serialize** (sync): walk the finished tree → HTML string.

        Does **not** call ``__enter__`` / ``__exit__``. Those only run while
        *building* the tree (``with tag:``). Typical pipeline::

            with div() as root:          # __enter__ / __exit__
                span("x")
            html = root.__render__()     # serialize only

        Thread-safe: holds the tree root lock for a consistent snapshot.
        """
        with multi_tree_lock(self):
            html_tokens = self._render([], 0, indent, pretty)
            return _encodable("".join(html_tokens))

    def _walk_render_tokens(self, indent_level, indent_str, pretty, _seen=None):
        """Yield HTML tokens while walking the tree (sync generator).

        Subclasses (Tags) may override for true open→children→close streaming.
        Default falls back to full ``_render`` token list.
        """
        yield from self._render([], indent_level, indent_str, pretty, _seen=_seen)

    async def __async_render__(
        self,
        indent="  ",
        pretty=True,
        *,
        chunk_size: int = 8,
    ):
        """Phase **serialize** (async): walk the finished tree → token stream.

        Does **not** call ``__aenter__`` / ``__aexit__``. Those only run while
        *building* the tree (``async with tag:``). Typical pipeline::

            async with div() as root:                 # __aenter__ / __aexit__
                span("x")
            async for tok in root.__async_render__():  # serialize only
                ...

        Trees built with sync ``with`` can also be streamed here (and the reverse
        works: async-built trees can use ``__render__``). Construction mode and
        serialization mode are independent; the recommended pairing is:

        * sync build (``with``) → ``__render__`` or sync token walk
        * async build (``async with``) → ``__async_render__`` stream

        Thread-safe & await-safe: tokens are snapshotted under the tree lock
        (same generation as sync ``__render__``), then yielded **without**
        holding the lock across ``await`` points.
        """
        import asyncio

        with multi_tree_lock(self):
            token = _NAMESPACE_MEMO.set({})
            try:
                tokens = list(self._walk_render_tokens(0, indent, pretty))
            finally:
                _NAMESPACE_MEMO.reset(token)
        n = 0
        for html_token in tokens:
            yield _encodable(html_token)
            n += 1
            if chunk_size and n % chunk_size == 0:
                await asyncio.sleep(0)

    def _render(self, sb, indent_level=0, indent_str="  ", pretty=True, _seen=None):
        # Cycle guard: parent.add(child); child.add(parent) must not blow the stack
        if _seen is None:
            _seen = set()
        sid = id(self)
        if sid in _seen:
            sb.append("<!--cycle:%s-->" % type(self).__name__)
            return sb
        _seen.add(sid)

        pretty = pretty and self.is_pretty

        name = self._tagname()

        # Workaround for python keywords and standard classes/methods
        # (del, object, input)
        if name and name[-1] == "_":
            name = name[:-1]
        if name and name[0] == "_":
            name = name[1:]
        name = checked_tag_name(name)

        # open tag
        sb.append("<")
        sb.append(name)

        for attribute, value in sorted(self.attributes.items()):
            if value is not False:  # False values must be omitted completely
                attribute = checked_attr_name(attribute)
                if value is True and attribute.lower() in self.boolean_attributes:
                    value = attribute
                text = _export_attr(
                    attribute,
                    value,
                    name,
                    lambda v: escape(str(safe_attr_value(attribute, v, name)), True),
                )
                sb.append(' %s="%s"' % (_for_export(attribute), text))

        sb.append(">")

        if not self.is_single:
            inline = self._render_children(
                sb, indent_level + 1, indent_str, pretty, _seen=_seen
            )

            if pretty and not inline:
                sb.append("\n")
                sb.append(indent_str * indent_level)

            # close tag
            sb.append("</")
            sb.append(name)
            sb.append(">")

        return sb

    def _render_children(self, sb, indent_level, indent_str, pretty, _seen=None):
        inline = True
        for child in self:
            if isinstance(child, dom_tag):
                if pretty and not child.is_inline:
                    inline = False
                    sb.append("\n")
                    sb.append(indent_str * indent_level)
                child._render(sb, indent_level, indent_str, pretty, _seen=_seen)
            else:
                sb.append(_export_value(child, str))

        return inline

    def __repr__(self):
        name = "%s.%s" % (self.__module__, type(self).__name__)

        attributes_len = len(self.attributes)
        attributes = "%s attribute" % attributes_len
        if attributes_len != 1:
            attributes += "s"

        children_len = len(self.children)
        children = "%s child" % children_len
        if children_len != 1:
            children += "ren"

        return "<%s at %x: %s, %s>" % (name, id(self), attributes, children)

    @classmethod
    def clean_attribute(cls, attribute):
        """
        Normalize attribute names for shorthand and work arounds for limitations
        in Python's syntax
        """

        # Shorthand
        attribute = {
            "cls": "class",
            "className": "class",
            "classname": "class",
            "classes": "class",
            "class_name": "class",
            "fr": "for",
            "html_for": "for",
            "htmlFor": "for",
            "for_": "for",
            "class_": "class",
        }.get(attribute, attribute)

        # Workaround for Python's reserved words
        if attribute[0] == "_":
            attribute = attribute[1:]

        # Workaround for dash
        special_prefix = any([attribute.startswith(x) for x in ("data_", "aria_")])
        if attribute in {"http_equiv"} or special_prefix:
            attribute = attribute.replace("_", "-")

        # Workaround for colon
        if attribute.split("_")[0] in ("xlink", "xml", "xmlns"):
            attribute = attribute.replace("_", ":", 1)

        return attribute

    @classmethod
    def clean_pair(cls, attribute, value):
        """
        This will call `clean_attribute` on the attribute and also allows for the
        creation of boolean attributes.

        Ex. input(selected=True) renders as input(selected="selected")
        """
        attribute = cls.clean_attribute(attribute)

        # An HTML boolean attribute keeps True (_set_attribute checks it and
        # the renderer writes name="name"), and so does one with words for
        # True and False. Any other True becomes its name.
        if (
            value is True
            and attribute.lower() not in cls.boolean_attributes
            and not true_false_words(attribute)
        ):
            # Other flags use name=name; WC flags need "true" for JS.
            if attribute in {
                "shadowroot",
                "shadow-root",
            }:
                value = "true"
            else:
                value = attribute

        # Ignore `if value is False`: this is filtered out in render()

        return (attribute, value)


_get_current_none = object()


def get_current(default=_get_current_none):
    """Current tag in the active build stack (sync with or async with).

    ContextVar-backed — correct for threads and asyncio Tasks.
    """
    stack = _WITH_STACK.get()
    if stack:
        return stack[-1].tag
    if default is _get_current_none:
        raise ValueError("no current context")
    return default


def attr(*args, **kwargs):
    """
    Set attributes on the current active tag context
    """
    c = get_current()
    dicts = args + (kwargs,)
    for d in dicts:
        for attr, value in d.items():
            c[attr] = value


# escape() is used in render
from ux_dom.dom.src.utils.dom_util import (
    BOOLEAN_ATTRIBUTES,
    boolean_attr_value,
    checked_attr_name,
    checked_tag_name,
    escape,
    safe_attr_value,
    template_filter,
    true_false_words,
)

dom_tag.boolean_attributes = BOOLEAN_ATTRIBUTES
