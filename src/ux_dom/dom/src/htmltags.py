# Copyright (c) 2022 ux_dom
#
# This software is released under the MIT License.
# https://opensource.org/licenses/MIT


"""Concrete HTML tag classes bound to Tags MRO (div, span, input, ...).

Imported via ux_dom.dom. Attribute cleaning: Tags.clean_attribute.
"""
import re

from ux_dom.dom.src.dom_tag import _NAMESPACE_MEMO
from ux_dom.dom.src.ext import _ascii_lower, _element_name
from ux_dom.dom.src import ext as extension
from ux_dom.dom.src.utils.dom_util import (
    _RCDATA_ELEMENTS,
    TEXT_STATE_ELEMENTS,
    checked_comment_text,
    checked_doctype,
    neutralize_raw_text,
)

# Tag attributes
_ATTR_GLOBAL = set(
    [
        "accesskey",
        "class",
        "class",
        "contenteditable",
        "contextmenu",
        "dir",
        "draggable",
        "id",
        "item",
        "hidden",
        "lang",
        "itemprop",
        "spellcheck",
        "style",
        "subject",
        "tabindex",
        "title",
    ]
)
_ATTR_EVENTS = set(
    [
        "onabort",
        "onblur",
        "oncanplay",
        "oncanplaythrough",
        "onchange",
        "onclick",
        "oncontextmenu",
        "ondblclick",
        "ondrag",
        "ondragend",
        "ondragenter",
        "ondragleave",
        "ondragover",
        "ondragstart",
        "ondrop",
        "ondurationchange",
        "onemptied",
        "onended",
        "onerror",
        "onfocus",
        "onformchange",
        "onforminput",
        "oninput",
        "oninvalid",
        "onkeydown",
        "onkeypress",
        "onkeyup",
        "onload",
        "onloadeddata",
        "onloadedmetadata",
        "onloadstart",
        "onmousedown",
        "onmousemove",
        "onmouseout",
        "onmouseover",
        "onmouseup",
        "onmousewheel",
        "onpause",
        "onplay",
        "onplaying",
        "onprogress",
        "onratechange",
        "onreadystatechange",
        "onscroll",
        "onseeked",
        "onseeking",
        "onselect",
        "onshow",
        "onstalled",
        "onsubmit",
        "onsuspend",
        "ontimeupdate",
        "onvolumechange",
        "onwaiting",
    ]
)

ERR_ATTRIBUTE = "attributes"
ERR_CONTEXT = "context"
ERR_CONTENT = "content"


__all__ = [
    "DocType",
    "html",
    "head",
    "title",
    "base",
    "link",
    "meta",
    "style",
    "script",
    "noscript",
    "body",
    "main",
    "section",
    "nav",
    "article",
    "aside",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hgroup",
    "header",
    "footer",
    "address",
    "p",
    "hr",
    "pre",
    "blockquote",
    "ol",
    "ul",
    "li",
    "dl",
    "dt",
    "dd",
    "figure",
    "figcaption",
    "div",
    "a",
    "em",
    "strong",
    "small",
    "s",
    "cite",
    "q",
    "dfn",
    "abbr",
    "time_",
    "code",
    "var",
    "samp",
    "kbd",
    "sub",
    "sup",
    "i",
    "b",
    "u",
    "mark",
    "ruby",
    "rt",
    "rp",
    "bdi",
    "bdo",
    "span",
    "br",
    "wbr",
    "ins",
    "del_",
    "img",
    "iframe",
    "embed",
    "object_",
    "param",
    "video",
    "audio",
    "source",
    "track",
    "canvas",
    "map_",
    "area",
    "table",
    "caption",
    "colgroup",
    "col",
    "tbody",
    "thead",
    "tfoot",
    "tr",
    "td",
    "th",
    "form",
    "fieldset",
    "legend",
    "label",
    "input_",
    "button",
    "select",
    "datalist",
    "optgroup",
    "option",
    "textarea",
    "keygen",
    "output",
    "progress",
    "meter",
    "details",
    "summary",
    "dialog",
    "command",
    "menu",
    "font",
    "comment",
    "template",
    "slot",
]


class DocType(extension.SingleTemplates):
    left_delimiter = "<!"
    right_delimiter = ">"
    self_dedent = False
    child_dedent = True
    enable_left_delimiter_space = False
    enable_right_delimiter_space = False

    def __init__(self, template_text="html", *dom_elements):
        """
        :param template_text:
        :param dom_elements: [optional] template
        """

        super(DocType, self).__init__(
            "DOCTYPE", checked_doctype(template_text), *dom_elements
        )


class html_tag(extension.Tags):
    def __init__(self, *args, **kwargs):
        """
        Creates a new html tag instance.
        """
        super(html_tag, self).__init__(*args, **kwargs)

    # def validate(self):
    #   '''
    #   Validate the tag. This will check the attributes, context, and contents and
    #   emit tuples in the form of: element, message.
    #   '''
    #   errors = []

    #   errors.extend(self.validate_attributes())
    #   errors.extend(self.validate_context())
    #   errors.extend(self.validate_content())

    #   return errors

    # def validate_attributes(self):
    #   '''
    #   Validate the tag attributes.
    #   '''
    #   return []

    # def validate_context(self):
    #   '''
    #   Validate the tag context.
    #   '''
    #   return []

    # def validate_content(self):
    #   '''
    #   Validate the content of the tag.
    #   '''
    #   return []

    # def _check_attributes(self, *attrs):
    #   valid = set([])
    #   for attr in attrs:
    #     if hasattr(attr, '__iter__'):
    #       valid |= set(attr)
    #     else:
    #       valid.add(attr)
    #   return set(list(self.attributes.iterkeys())) - valid


################################################################################
############################### Html Tag Classes ###############################
################################################################################

# Root element


class html(html_tag):
    """
    The html element represents the root of an HTML document.
    """

    pass
    # def validate_attributes(self):
    #   errors = []
    #   for invalid in self._check_attributes(_ATTR_GLOBAL, 'manifest'):
    #     errors.append( (self, ERR_ATTRIBUTE, 'Invalid attribute: "%s"' % invalid) )
    #   return errors

    # def validate_context(self):
    #   if self.parent is not None and not isinstance(self.parent, iframe):
    #     return [(self, ERR_CONTEXT, 'Must be root element or child of an <iframe>')]
    #   return []

    # def validate_content(self):
    #   if len(self) != 2 or not isinstance(self[0], head) or not isinstance(self[1], body):
    #     return [(self, ERR_CONTENT, 'Children must be <head> and then <body>.')]
    #   return []


# Document metadata
class head(html_tag):
    """
    The head element represents a collection of metadata for the document.
    """

    pass


class title(html_tag):
    """
    The title element represents the document's title or name. Authors should use
    titles that identify their documents even when they are used out of context,
    for example in a user's history or bookmarks, or in search results. The
    document's title is often different from its first heading, since the first
    heading does not have to stand alone when taken out of context.
    """

    def _get_text(self):
        return "".join(self._find(str))

    def _set_text(self, text):
        self._clear()
        self._add(text)

    text = property(_get_text, _set_text)


class base(html_tag):
    """
    The base element allows authors to specify the document base URL for the
    purposes of resolving relative URLs, and the name of the default browsing
    context for the purposes of following hyperlinks. The element does not
    represent any content beyond this information.
    """

    is_single = True


class link(html_tag):
    """
    The link element allows authors to link their document to other resources.
    """

    is_single = True


class meta(html_tag):
    """
    The meta element represents various kinds of metadata that cannot be
    expressed using the title, base, link, style, and script elements.
    """

    is_single = True


# HTML spec §13.2.6 (tree construction dispatcher): below these elements the
# HTML rules apply again, so <style> / <script> are raw text there.
_SVG_HTML_INTEGRATION_POINTS = frozenset({"foreignobject", "desc", "title"})
_MATHML_TEXT_INTEGRATION_POINTS = frozenset({"mi", "mo", "mn", "ms", "mtext"})
_MATHML_SPECIAL = _MATHML_TEXT_INTEGRATION_POINTS | {"annotation-xml"}
_HTML_ENCODINGS = frozenset({"text/html", "application/xhtml+xml"})
# §13.2.6.5: in foreign content these start tags pop the parser back to HTML
# (``font`` only with one of these attributes).
_BREAKOUT_ELEMENTS = frozenset({
    "b", "big", "blockquote", "body", "br", "center", "code", "dd", "div", "dl",
    "dt", "em", "embed", "h1", "h2", "h3", "h4", "h5", "h6", "head", "hr", "i",
    "img", "li", "listing", "menu", "meta", "nobr", "ol", "p", "pre", "ruby",
    "s", "small", "span", "strong", "strike", "sub", "sup", "table", "tt", "u",
    "ul", "var",
})
_FONT_BREAKOUT_ATTRS = frozenset({"color", "face", "size"})
# HTML elements whose body the tokenizer reads as text, not tags.
_TEXT_BODY_ELEMENTS = TEXT_STATE_ELEMENTS | {"script", "style", "plaintext"}
# HTML elements the parser may pop, or not push, without their own end tag
# (§13.2.6.4.7): void, implied end tags, adoption agency, table / select /
# form / template / button / heading rules, ignored start tags, and the
# elements whose start or end tag pops what is above them. Any other
# element in a run is closed only by its own end tag.
_MAY_CLOSE_EARLY = frozenset({
    "a", "applet", "area", "b", "base", "basefont", "bgsound", "big", "body",
    "br", "button", "caption", "code", "col", "colgroup", "dd", "dt", "em",
    "embed", "font", "form", "frame", "frameset", "h1", "h2", "h3", "h4", "h5",
    "h6", "head", "hr", "html", "i", "image", "img", "input", "keygen", "li",
    "link", "marquee", "meta", "nobr", "object", "optgroup", "option", "p",
    "param", "rb", "rp", "rt", "rtc", "s", "select", "small", "source",
    "strike", "strong", "table", "tbody", "td", "template", "tfoot", "th",
    "thead", "tr", "track", "tt", "u", "wbr",
})


def _attr_names(node):
    """ASCII-lowercase ``name -> value`` of the attributes ``node`` renders."""
    control = getattr(node, "CONTROL_ATTRS", ())
    return [
        (_ascii_lower(k), v)
        for k, v in sorted(node.attributes.items())
        if k not in control and v is not False
    ]


def _html_encoding(node, every=True):
    # Attributes render sorted and a browser keeps the first duplicate.
    # ``every``: every spelling of ``encoding`` must name HTML (it counts as an
    # integration point only then); otherwise any spelling may.
    values = [v for k, v in _attr_names(node) if k == "encoding"]
    test = all if every else any
    return bool(values) and test(
        isinstance(v, str) and _ascii_lower(v) in _HTML_ENCODINGS for v in values
    )


class _Open:
    """An open element of the parser: name, namespace (``"text"`` inside an HTML
    text body) and the elements that may be the current node below it.

    A parser state is its top ``_Open`` (``None``: the document). States share
    what is below them, so an element adds a few objects, not one stack per
    combination of early closes. It never changes, so what the parser finds
    below it is kept and not searched again for every later sibling.
    """

    __slots__ = ("name", "ns", "el", "below", "foreign", "run", "early", "ends")

    def __init__(self, name, ns, el, below):
        self.name, self.ns, self.el, self.below = name, ns, el, below
        self.foreign = ns != "html" or any(b and b.foreign for b in below)
        #: The foreign elements right below a run of HTML elements, and those
        #: of them that ``_settle`` adds.
        self.run = self.early = ()
        self.ends: dict = {}  # ``_end_tag`` by name
        if ns == "html":
            open_below = [b for b in below if b is not None]
            self.run = _union([(b,) if b.ns != "html" else b.run for b in open_below])
            self.early = (
                self.run
                if name in _MAY_CLOSE_EARLY
                else _union([b.early for b in open_below])
            )


def _union(groups):
    if len(groups) == 1:
        return groups[0]
    return tuple(dict.fromkeys(top for group in groups for top in group))


def _html_rules(top, name):
    """True if the parser handles start tag ``name`` by the HTML rules when
    ``top`` (an open element, ``None`` for the document) is the current node."""
    if top is None or top.ns == "html":
        return True
    if top.ns == "svg":
        return top.name in _SVG_HTML_INTEGRATION_POINTS
    return (
        top.name in _MATHML_TEXT_INTEGRATION_POINTS
        and name not in ("mglyph", "malignmark")
    ) or (top.name == "annotation-xml" and (name == "svg" or _html_encoding(top.el)))


def _ends_breakout(top):
    # A breakout pops up to an HTML element or an integration point. Here an
    # ``annotation-xml`` stops it if any ``encoding`` names HTML: popping
    # less keeps more of the tree foreign.
    if top.ns == "svg":
        return top.name in _SVG_HTML_INTEGRATION_POINTS
    if top.ns == "math":
        return top.name in _MATHML_TEXT_INTEGRATION_POINTS or (
            top.name == "annotation-xml" and _html_encoding(top.el, every=False)
        )
    return True


def _special(top):
    # Where an HTML end tag stops looking for its element. Every HTML element
    # counts: the walk then pops less, and ``_settle`` covers the rest.
    if top.ns == "svg":
        return top.name in _SVG_HTML_INTEGRATION_POINTS
    return top.ns == "html" or top.name in _MATHML_SPECIAL


def _down_to(top, stop):
    """The first states from ``top`` down for which ``stop`` holds, or the
    document (``None``)."""
    out, seen, todo = [], set(), [top]
    while todo:
        state = todo.pop()
        if state in seen:
            continue
        seen.add(state)
        if state is None or stop(state):
            out.append(state)
        else:
            todo.extend(reversed(state.below))
    return out


def _start_tag(states, name, el):
    """``{namespace: states}`` after the parser reads the start tag of ``el``."""
    below: dict = {}
    text = []  # inside an HTML text body: not a tag
    for top in states:
        if top is not None and top.ns == "text":
            text.append(top)
        elif _html_rules(top, name):
            ns = name if name in ("svg", "math") else "html"
            below.setdefault(ns, {})[top] = None
        elif name in _BREAKOUT_ELEMENTS or (
            name == "font"
            and any(k in _FONT_BREAKOUT_ATTRS for k, _ in _attr_names(el))
        ):
            popped = dict.fromkeys(_down_to(top, _ends_breakout))
            below.setdefault("html", {}).update(popped)
        else:
            below.setdefault(top.ns, {})[top] = None
    out = {}
    for ns, tops in below.items():
        if ns == "html" and name in _TEXT_BODY_ELEMENTS:
            # The tokenizer reads text up to the next ``</name``.
            out[ns] = [_Open(name, "text", el, tuple(tops))]
        elif ns == "html" and el.is_single:
            out[ns] = list(tops)
        else:  # a tag that writes no end tag stays open in foreign content
            out[ns] = [_Open(name, ns, el, tuple(tops))]
    if text:
        out["html"] = text + out.get("html", [])
    return out


def _end_tag(top, name):
    """The states after the parser reads end tag ``name`` (§13.2.6.5, §13.2.6.4.7).

    An end tag whose element the parser already popped still matches by name:
    in foreign content it pops the nearest open foreign element of that name.
    Where only some of the states below ``top`` hold the element, ``top`` stays
    as well: one state too many can only make the answer foreign.
    """
    if top is None:
        return [None]
    if name not in top.ends:
        top.ends[name] = _find_end(top, name)
    return top.ends[name]


def _find_end(top, name):
    if top.ns == "text":
        return list(top.below) if top.name == name else [top]
    out: dict = {}
    tops = [top]
    if top.ns != "html":
        if name in ("br", "p"):  # a breakout, like their start tags
            tops = _down_to(top, _ends_breakout)
        else:
            ends = _down_to(top, lambda s: s.ns == "html" or s.name == name)
            for end in ends:
                if end is not None and end.ns != "html":
                    out.update(dict.fromkeys(end.below))
            if all(end is not None and end.ns != "html" for end in ends):
                return list(out)
    for state in tops:
        for end in _down_to(
            state,
            lambda s: (s.name, s.ns) == (name, "html")
            or (name != "template" and _special(s)),
        ):
            if end is not None and (end.name, end.ns) == (name, "html"):
                out.update(dict.fromkeys(end.below))
            else:
                out[state] = None
    return list(out)


def _end_tag_written(node, name):
    """False if ``node`` writes no end tag, or #91 escapes it: a ``title`` /
    ``textarea`` below another one writes ``&lt;/name``, which is text."""
    if node.is_single:
        return False
    if name not in _RCDATA_ELEMENTS:
        return True
    parent, seen = node.parent, {id(node)}
    while parent is not None and id(parent) not in seen:
        if _element_name(parent) == name:
            return False
        seen.add(id(parent))
        parent = parent.parent
    return True


def _settle(states):
    """The states, each with the state in which the HTML elements on top were
    already closed by the parser (a ``<div>`` closes a ``<p>``, an ``<a>``
    closes an ``<a>``, ``<img>`` is void …) back to the integration point below
    them. The tree does not say which, so both count. A run of elements none of
    which ``_MAY_CLOSE_EARLY`` names is still open."""
    out = dict.fromkeys(states)
    for top in states:
        if top is not None:
            out.update(dict.fromkeys(top.early))
    return list(out)


def _feed(states, node, seen=frozenset()):
    """The parser states after the tags ``node`` writes."""
    if not isinstance(node, extension.Tags) or node.left_delimiter != "<":
        return states  # text, raw(), lazy, comments, template syntax: no tags
    if id(node) in seen:
        return states
    seen = seen | {id(node)}
    name = _element_name(node)
    if name is None:  # a tag-less wrapper renders its children in place
        for child in node.children:
            states = _feed(states, child, seen)
        return states
    # Raw text / RCDATA / RAWTEXT bodies and the CDATA of a foreign
    # style / script hold no tags.
    text, inner = [], []
    for ns, opened in _start_tag(states, name, node).items():
        no_tags = (
            name in _TEXT_BODY_ELEMENTS
            if ns == "html"
            else isinstance(node, _RawTextElement)
        )
        (text if no_tags else inner).extend(opened)
    if inner:
        # All states go through the children at once: one walk per element.
        inner = _settle(inner)
        for child in node.children:
            inner = _feed(inner, child, seen)
    return _close(text + inner, node, name)


def _close(states, node, name):
    """The states after ``node`` ended, with its end tag if it writes one."""
    if name is not None and _end_tag_written(node, name):
        states = [end for top in states for end in _end_tag(top, name)]
    return _settle(states)


def _foreign_open(states):
    return any(top is not None and top.foreign for top in states)


def _replay(states, children, memo):
    """The parser states after ``children``. Earlier siblings matter only
    while foreign content is open."""
    for child in children:
        if _foreign_open(states):
            states = _finish(states, child, memo)
    return states


def _finish(states, node, memo):
    """``_feed`` that resumes the replay of a node already on a render path."""
    rec = memo.get(id(node))
    name = _element_name(node)
    if (
        rec is None
        or rec[0] is not node
        or rec[6] is not states
        or name in _TEXT_BODY_ELEMENTS
        or isinstance(node, _RawTextElement)
    ):
        return _feed(states, node)
    out = _replay(rec[5], node.children[rec[4] :], memo)
    rec[4], rec[5] = len(node.children), out
    return _close(out, node, name)


def _states_before(rec, child, memo):
    """The parser states before ``child``, whose parent's record is ``rec``.

    The record keeps a cursor over the parent's children, so a render that
    asks in document order replays each sibling once.
    """
    node, k, states = rec[0], rec[4], rec[5]
    children = getattr(node, "children", ())
    j = next((i for i in range(k, len(children)) if children[i] is child), None)
    if j is not None:
        rec[4], rec[5] = j, _replay(states, children[k:j], memo)
        return rec[5]
    # Asked out of order, or not a child at all (``lazy`` renders one in
    # place, which sees no siblings).
    j = next((i for i in range(k) if children[i] is child), 0)
    return _replay(rec[3], children[:j], memo)


def _parsed_namespace(node):
    """``"html"``, ``"svg"`` or ``"math"``: the namespace an HTML parser gives
    ``node`` where the tree puts it (§13.2.6).

    The parser's stack of open elements is replayed from the root over the
    tags written before ``node``, including breakouts (§13.2.6.5): a start tag
    such as ``<p>`` in foreign content pops back to HTML, for its descendants
    and for every later sibling. Where the HTML rules may have closed an
    element early (``_settle``), every possible state is kept, and ``node``
    is HTML only if it is HTML in all of them.

    Within one render pass (``_NAMESPACE_MEMO``) each node on a path keeps its
    record, so the replay stays linear in the size of the tree.
    """
    memo = _NAMESPACE_MEMO.get()
    if memo is None:
        memo = {}
    path, seen, rec = [], set(), None
    while node is not None and id(node) not in seen:
        hit = memo.get(id(node))
        parent = getattr(node, "parent", None)
        if hit is not None and hit[0] is node and hit[1] is parent:
            rec = hit
            break
        seen.add(id(node))
        path.append(node)
        node = parent
    for el in reversed(path):
        if rec is None:
            states, namespaces = [None], ["html"]
        else:
            states, namespaces = _states_before(rec, el, memo), rec[2]
        base, name = states, _element_name(el)
        if name is not None:
            opened = _start_tag(states, name, el)
            namespaces = list(opened)
            states = _settle([top for tops in opened.values() for top in tops])
        # [node, parent, namespaces, states after the start tag, cursor
        #  index, states before that child, states before the start tag]
        rec = [el, getattr(el, "parent", None), namespaces, states, 0, states, base]
        memo[id(el)] = rec
    return next((ns for ns in rec[2] if ns != "html"), "html") if rec else "html"


# An author's own outer ``<![CDATA[ ... ]]>`` (the usual SVG idiom), with no
# ``]]>`` inside it. It is unwrapped and wrapped again by the renderer.
_AUTHOR_CDATA = re.compile(r"\s*<!\[CDATA\[((?:(?!\]\]>).)*)\]\]>\s*", re.S)


def _cdata(text):
    """``text`` as one CDATA section; a ``]]>`` in it is split across two."""
    m = _AUTHOR_CDATA.fullmatch(text)
    if m:
        text = m.group(1)
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


class _RawTextElement(html_tag):
    """Raw text element (``script`` / ``style``, HTML spec §13.1.2).

    Children render verbatim, then end-tag / ``<!--`` breakouts are neutralized
    over the **joined** body, so a hazard split across children (``"</scr"``,
    ``"ipt>"``), added later, or set by index cannot close the element. Overriding
    ``_render_children`` also routes the async compact walker through ``_render``
    (``ext._delegates_to_render``), so sync and async output are identical.

    Inside ``<svg>`` / ``<math>`` (foreign content, §13.2.6.5) the element is
    not raw text: the parser reads its body as markup. There the body is one
    CDATA section, which the parser keeps verbatim (§13.2.5.42), so the CSS or
    JS is the author's text. It is neutralized first as well. After a
    breakout tag (``svg(div(), style())``) the parser is back in HTML, and so
    is the model (``_parsed_namespace``): the body is raw text again.
    """

    def _render_children(self, sb, indent_level, indent_str, pretty, _seen=None):
        body: list = []
        inline = super()._render_children(
            body, indent_level, indent_str, pretty, _seen=_seen
        )
        text = neutralize_raw_text("".join(map(str, body)), self.raw_text)
        sb.append(text if _parsed_namespace(self) == "html" else _cdata(text))
        return inline


class style(_RawTextElement):
    """
    The style element allows authors to embed style information in their
    documents. The style element is one of several inputs to the styling
    processing model. The element does not represent content for the user.

    Raw text element: children render verbatim (no HTML escaping); ``</style``
    in the joined body is neutralized so text cannot close the element.
    """

    raw_text = "style"


# Scripting
class script(_RawTextElement):
    """
    The script element allows authors to include dynamic script and data blocks
    in their documents. The element does not represent content for the user.

    Raw text element: children render verbatim (``a < b && c``); only
    ``</script`` and ``<!--`` in the joined body are neutralized
    (``<\\/script``, ``\\u003C!--``), both valid in JS, JSON and u-flag regex.
    """

    raw_text = "script"


class noscript(html_tag):
    """
    The noscript element represents nothing if scripting is enabled, and
    represents its children if scripting is disabled. It is used to present
    different markup to user agents that support scripting and those that don't
    support scripting, by affecting how the document is parsed.
    """

    pass


# Sections
class body(html_tag):
    """
    The body element represents the main content of the document.
    """

    pass


class main(html_tag):
    """
    The main content area of a document includes content that is unique to that
    document and excludes content that is repeated across a set of documents such
    as site navigation links, copyright information, site logos and banners and
    search forms (unless the document or application's main function is that of a
    search form).
    """


class section(html_tag):
    """
    The section element represents a generic section of a document or
    application. A section, in this context, is a thematic grouping of content,
    typically with a heading.
    """

    pass


class nav(html_tag):
    """
    The nav element represents a section of a page that links to other pages or
    to parts within the page: a section with navigation links.
    """

    pass


class article(html_tag):
    """
    The article element represents a self-contained composition in a document,
    page, application, or site and that is, in principle, independently
    distributable or reusable, e.g. in syndication. This could be a forum post, a
    magazine or newspaper article, a blog entry, a user-submitted comment, an
    interactive widget or gadget, or any other independent item of content.
    """

    pass


class aside(html_tag):
    """
    The aside element represents a section of a page that consists of content
    that is tangentially related to the content around the aside element, and
    which could be considered separate from that content. Such sections are
    often represented as sidebars in printed typography.
    """

    pass


class h1(html_tag):
    """
    Represents the highest ranking heading.
    """

    pass


class h2(html_tag):
    """
    Represents the second-highest ranking heading.
    """

    pass


class h3(html_tag):
    """
    Represents the third-highest ranking heading.
    """

    pass


class h4(html_tag):
    """
    Represents the fourth-highest ranking heading.
    """

    pass


class h5(html_tag):
    """
    Represents the fifth-highest ranking heading.
    """

    pass


class h6(html_tag):
    """
    Represents the sixth-highest ranking heading.
    """

    pass


class hgroup(html_tag):
    """
    The hgroup element represents the heading of a section. The element is used
    to group a set of h1-h6 elements when the heading has multiple levels, such
    as subheadings, alternative titles, or taglines.
    """

    pass


class header(html_tag):
    """
    The header element represents a group of introductory or navigational aids.
    """

    pass


class footer(html_tag):
    """
    The footer element represents a footer for its nearest ancestor sectioning
    content or sectioning root element. A footer typically contains information
    about its section such as who wrote it, links to related documents,
    copyright data, and the like.
    """

    pass


class address(html_tag):
    """
    The address element represents the contact information for its nearest
    article or body element ancestor. If that is the body element, then the
    contact information applies to the document as a whole.
    """

    pass


# Grouping content
class p(html_tag):
    """
    The p element represents a paragraph.
    """

    pass


class hr(html_tag):
    """
    The hr element represents a paragraph-level thematic break, e.g. a scene
    change in a story, or a transition to another topic within a section of a
    reference book.
    """

    is_single = True


class pre(html_tag):
    """
    The pre element represents a block of preformatted text, in which structure
    is represented by typographic conventions rather than by elements.
    """


class blockquote(html_tag):
    """
    The blockquote element represents a section that is quoted from another
    source.
    """

    pass


class ol(html_tag):
    """
    The ol element represents a list of items, where the items have been
    intentionally ordered, such that changing the order would change the
    meaning of the document.
    """

    pass


class ul(html_tag):
    """
    The ul element represents a list of items, where the order of the items is
    not important - that is, where changing the order would not materially change
    the meaning of the document.
    """

    pass


class li(html_tag):
    """
    The li element represents a list item. If its parent element is an ol, ul, or
    menu element, then the element is an item of the parent element's list, as
    defined for those elements. Otherwise, the list item has no defined
    list-related relationship to any other li element.
    """

    pass


class dl(html_tag):
    """
    The dl element represents an association list consisting of zero or more
    name-value groups (a description list). Each group must consist of one or
    more names (dt elements) followed by one or more values (dd elements).
    Within a single dl element, there should not be more than one dt element for
    each name.
    """

    pass


class dt(html_tag):
    """
    The dt element represents the term, or name, part of a term-description group
    in a description list (dl element).
    """

    pass


class dd(html_tag):
    """
    The dd element represents the description, definition, or value, part of a
    term-description group in a description list (dl element).
    """

    pass


class figure(html_tag):
    """
    The figure element represents some flow content, optionally with a caption,
    that is self-contained and is typically referenced as a single unit from the
    main flow of the document.
    """

    pass


class figcaption(html_tag):
    """
    The figcaption element represents a caption or legend for the rest of the
    contents of the figcaption element's parent figure element, if any.
    """

    pass


class div(html_tag):
    """
    The div element has no special meaning at all. It represents its children. It
    can be used with the class, lang, and title attributes to mark up semantics
    common to a group of consecutive elements.
    """

    pass


# Text semantics
class a(html_tag):
    """
    If the a element has an href attribute, then it represents a hyperlink (a
    hypertext anchor).

    If the a element has no href attribute, then the element represents a
    placeholder for where a link might otherwise have been placed, if it had been
    relevant.
    """

    pass


class em(html_tag):
    """
    The em element represents stress emphasis of its contents.
    """

    pass


class strong(html_tag):
    """
    The strong element represents strong importance for its contents.
    """

    pass


class small(html_tag):
    """
    The small element represents side comments such as small print.
    """

    pass


class s(html_tag):
    """
    The s element represents contents that are no longer accurate or no longer
    relevant.
    """

    pass


class cite(html_tag):
    """
    The cite element represents the title of a work (e.g. a book, a paper, an
    essay, a poem, a score, a song, a script, a film, a TV show, a game, a
    sculpture, a painting, a theatre production, a play, an opera, a musical, an
    exhibition, a legal case report, etc). This can be a work that is being
    quoted or referenced in detail (i.e. a citation), or it can just be a work
    that is mentioned in passing.
    """

    pass


class q(html_tag):
    """
    The q element represents some phrasing content quoted from another source.
    """

    pass


class dfn(html_tag):
    """
    The dfn element represents the defining instance of a term. The paragraph,
    description list group, or section that is the nearest ancestor of the dfn
    element must also contain the definition(s) for the term given by the dfn
    element.
    """

    pass


class abbr(html_tag):
    """
    The abbr element represents an abbreviation or acronym, optionally with its
    expansion. The title attribute may be used to provide an expansion of the
    abbreviation. The attribute, if specified, must contain an expansion of the
    abbreviation, and nothing else.
    """

    pass


class time_(html_tag):
    """
    The time element represents either a time on a 24 hour clock, or a precise
    date in the proleptic Gregorian calendar, optionally with a time and a
    time-zone offset.
    """

    pass



class code(html_tag):
    """
    The code element represents a fragment of computer code. This could be an XML
    element name, a filename, a computer program, or any other string that a
    computer would recognize.
    """

    pass


class var(html_tag):
    """
    The var element represents a variable. This could be an actual variable in a
    mathematical expression or programming context, an identifier representing a
    constant, a function parameter, or just be a term used as a placeholder in
    prose.
    """

    pass


class samp(html_tag):
    """
    The samp element represents (sample) output from a program or computing
    system.
    """

    pass


class kbd(html_tag):
    """
    The kbd element represents user input (typically keyboard input, although it
    may also be used to represent other input, such as voice commands).
    """

    pass


class sub(html_tag):
    """
    The sub element represents a subscript.
    """

    pass


class sup(html_tag):
    """
    The sup element represents a superscript.
    """

    pass


class i(html_tag):
    """
    The i element represents a span of text in an alternate voice or mood, or
    otherwise offset from the normal prose in a manner indicating a different
    quality of text, such as a taxonomic designation, a technical term, an
    idiomatic phrase from another language, a thought, or a ship name in Western
    texts.
    """

    pass


class b(html_tag):
    """
    The b element represents a span of text to which attention is being drawn for
    utilitarian purposes without conveying any extra importance and with no
    implication of an alternate voice or mood, such as key words in a document
    abstract, product names in a review, actionable words in interactive
    text-driven software, or an article lede.
    """

    pass


class u(html_tag):
    """
    The u element represents a span of text with an unarticulated, though
    explicitly rendered, non-textual annotation, such as labeling the text as
    being a proper name in Chinese text (a Chinese proper name mark), or
    labeling the text as being misspelt.
    """

    pass


class mark(html_tag):
    """
    The mark element represents a run of text in one document marked or
    highlighted for reference purposes, due to its relevance in another context.
    When used in a quotation or other block of text referred to from the prose,
    it indicates a highlight that was not originally present but which has been
    added to bring the reader's attention to a part of the text that might not
    have been considered important by the original author when the block was
    originally written, but which is now under previously unexpected scrutiny.
    When used in the main prose of a document, it indicates a part of the
    document that has been highlighted due to its likely relevance to the user's
    current activity.
    """

    pass


class ruby(html_tag):
    """
    The ruby element allows one or more spans of phrasing content to be marked
    with ruby annotations. Ruby annotations are short runs of text presented
    alongside base text, primarily used in East Asian typography as a guide for
    pronunciation or to include other annotations. In Japanese, this form of
    typography is also known as furigana.
    """

    pass


class rt(html_tag):
    """
    The rt element marks the ruby text component of a ruby annotation.
    """

    pass


class rp(html_tag):
    """
    The rp element can be used to provide parentheses around a ruby text
    component of a ruby annotation, to be shown by user agents that don't support
    ruby annotations.
    """

    pass


class bdi(html_tag):
    """
    The bdi element represents a span of text that is to be isolated from its
    surroundings for the purposes of bidirectional text formatting.
    """

    pass


class bdo(html_tag):
    """
    The bdo element represents explicit text directionality formatting control
    for its children. It allows authors to override the Unicode bidirectional
    algorithm by explicitly specifying a direction override.
    """

    pass


class span(html_tag):
    """
    The span element doesn't mean anything on its own, but can be useful when
    used together with the global attributes, e.g. class, lang, or dir. It
    represents its children.
    """

    pass


class br(html_tag):
    """
    The br element represents a line break.
    """

    is_single = True
    is_inline = True


class wbr(html_tag):
    """
    The wbr element represents a line break opportunity.
    """

    is_single = True
    is_inline = True


# Edits
class ins(html_tag):
    """
    The ins element represents an addition to the document.
    """

    pass


class del_(html_tag):
    """
    The del element represents a removal from the document.
    """

    pass



# Embedded content
class img(html_tag):
    """
    An img element represents an image.
    """

    is_single = True
    child_dedent = True


class iframe(html_tag):
    """
    The iframe element represents a nested browsing context.
    """

    pass


class embed(html_tag):
    """
    The embed element represents an integration point for an external (typically
    non-HTML) application or interactive content.
    """

    is_single = True


class object_(html_tag):
    """
    The object element can represent an external resource, which, depending on
    the type of the resource, will either be treated as an image, as a nested
    browsing context, or as an external resource to be processed by a plugin.
    """

    pass



class param(html_tag):
    """
    The param element defines parameters for plugins invoked by object elements.
    It does not represent anything on its own.
    """

    pass


class video(html_tag):
    """
    A video element is used for playing videos or movies, and audio files with
    captions.
    """

    pass


class audio(html_tag):
    """
    An audio element represents a sound or audio stream.
    """

    pass


class source(html_tag):
    """
    The source element allows authors to specify multiple alternative media
    resources for media elements. It does not represent anything on its own.
    """

    is_single = True


class track(html_tag):
    """
    The track element allows authors to specify explicit external timed text
    tracks for media elements. It does not represent anything on its own.
    """

    is_single = True


class canvas(html_tag):
    """
    The canvas element provides scripts with a resolution-dependent bitmap
    canvas, which can be used for rendering graphs, game graphics, or other
    visual images on the fly.
    """

    pass


class map_(html_tag):
    """
    The map element, in conjunction with any area element descendants, defines an
    image map. The element represents its children.
    """

    pass



class area(html_tag):
    """
    The area element represents either a hyperlink with some text and a
    corresponding area on an image map, or a dead area on an image map.
    """

    is_single = True


# Tabular data
class table(html_tag):
    """
    The table element represents data with more than one dimension, in the form
    of a table.
    """

    pass


class caption(html_tag):
    """
    The caption element represents the title of the table that is its parent, if
    it has a parent and that is a table element.
    """

    pass


class colgroup(html_tag):
    """
    The colgroup element represents a group of one or more columns in the table
    that is its parent, if it has a parent and that is a table element.
    """

    pass


class col(html_tag):
    """
    If a col element has a parent and that is a colgroup element that itself has
    a parent that is a table element, then the col element represents one or more
    columns in the column group represented by that colgroup.
    """

    is_single = True


class tbody(html_tag):
    """
    The tbody element represents a block of rows that consist of a body of data
    for the parent table element, if the tbody element has a parent and it is a
    table.
    """

    pass


class thead(html_tag):
    """
    The thead element represents the block of rows that consist of the column
    labels (headers) for the parent table element, if the thead element has a
    parent and it is a table.
    """

    pass


class tfoot(html_tag):
    """
    The tfoot element represents the block of rows that consist of the column
    summaries (footers) for the parent table element, if the tfoot element has a
    parent and it is a table.
    """

    pass


class tr(html_tag):
    """
    The tr element represents a row of cells in a table.
    """

    pass


class td(html_tag):
    """
    The td element represents a data cell in a table.
    """

    pass


class th(html_tag):
    """
    The th element represents a header cell in a table.
    """

    pass


# Forms
class form(html_tag):
    """
    The form element represents a collection of form-associated elements, some of
    which can represent editable values that can be submitted to a server for
    processing.
    """

    pass


class fieldset(html_tag):
    """
    The fieldset element represents a set of form controls optionally grouped
    under a common name.
    """

    pass


class legend(html_tag):
    """
    The legend element represents a caption for the rest of the contents of the
    legend element's parent fieldset element, if any.
    """

    pass


class label(html_tag):
    """
    The label represents a caption in a user interface. The caption can be
    associated with a specific form control, known as the label element's labeled
    control, either using for attribute, or by putting the form control inside
    the label element itself.
    """

    pass


class input_(html_tag):
    """
    The input element represents a typed data field, usually with a form control
    to allow the user to edit the data.
    """

    is_single = True



class button(html_tag):
    """
    The button element represents a button. If the element is not disabled, then
    the user agent should allow the user to activate the button.
    """

    pass


class select(html_tag):
    """
    The select element represents a control for selecting amongst a set of
    options.
    """

    pass


class datalist(html_tag):
    """
    The datalist element represents a set of option elements that represent
    predefined options for other controls. The contents of the element represents
    fallback content for legacy user agents, intermixed with option elements that
    represent the predefined options. In the rendering, the datalist element
    represents nothing and it, along with its children, should be hidden.
    """

    pass


class optgroup(html_tag):
    """
    The optgroup element represents a group of option elements with a common
    label.
    """

    pass


class option(html_tag):
    """
    The option element represents an option in a select element or as part of a
    list of suggestions in a datalist element.
    """

    pass


class textarea(html_tag):
    """
    The textarea element represents a multiline plain text edit control for the
    element's raw value. The contents of the control represent the control's
    default value.
    """


class keygen(html_tag):
    """
    The keygen element represents a key pair generator control. When the
    control's form is submitted, the private key is stored in the local keystore,
    and the public key is packaged and sent to the server.
    """

    pass


class output(html_tag):
    """
    The output element represents the result of a calculation.
    """

    pass


class progress(html_tag):
    """
    The progress element represents the completion progress of a task. The
    progress is either indeterminate, indicating that progress is being made but
    that it is not clear how much more work remains to be done before the task is
    complete (e.g. because the task is waiting for a remote host to respond), or
    the progress is a number in the range zero to a maximum, giving the fraction
    of work that has so far been completed.
    """

    pass


class meter(html_tag):
    """
    The meter element represents a scalar measurement within a known range, or a
    fractional value; for example disk usage, the relevance of a query result, or
    the fraction of a voting population to have selected a particular candidate.
    """

    pass


# Interactive elements
class details(html_tag):
    """
    The details element represents a disclosure widget from which the user can
    obtain additional information or controls.
    """

    pass


class summary(html_tag):
    """
    The summary element represents a summary, caption, or legend for the rest of
    the contents of the summary element's parent details element, if any.
    """

    pass


class dialog(html_tag):
    """
    The dialog element represents a box or window that the user can answer or
    close. ``open=True`` shows it.
    """

    pass


class command(html_tag):
    """
    The command element represents a command that the user can invoke.
    """

    pass


class menu(html_tag):
    """
    The menu element represents a list of commands.
    """

    pass


class font(html_tag):
    """
    The font element represents the font in a html .
    """

    pass


class comment(extension.SingleTemplates):
    left_delimiter = "<!--"
    right_delimiter = "-->"
    enable_left_delimiter_space = True
    enable_right_delimiter_space = True

    """
    <-- comments -->
    """

    def __init__(self, comments):
        super().__init__("", checked_comment_text(comments))


class template(html_tag):
    "The template element represents a template."

    pass


class slot(html_tag):
    "The slot element represents a slot."

    pass


if __name__ == "__main__":
    from ux_dom.dom.src.utils.dom_util import dom_text

    print(comment("sjskdj"))
    print(div(div(div(div(script("aa")), __inline=True))))
    print(extension.PlaceholderTag(dom_text("a"), dom_text("b"), dom_text("  c data")))
    print(extension.PlaceholderTag("h", "h", "h"))
    print(div(div(img(img(), img(self_dedent=True), div()), img(), div(div()))))
    print(div(div(div(img(div(div(img())))))))
    print(div(div(self_dedent=True), child_dedent=False))
    print(div(div(self_dedent=False), child_dedent=False))
    print((div() & p() & div()))
