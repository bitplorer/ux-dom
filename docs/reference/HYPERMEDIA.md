# Alpine · Jinja · HTMX · Slots · Web Components

> **Diátaxis:** reference · **Canonical:** `docs/reference/HYPERMEDIA.md` · **Layer:** ux-dom  
> Map: [INDEX.md](../INDEX.md).

Honest map of what ux-dom provides, how to use it, and how thoroughly it is tested.

## Coverage status (0.1.0)

| Area | Library API | Examples | Unit tests | Headless browser |
|------|-------------|----------|------------|------------------|
| **XElement / CustomElement / WebComponent** | ✓ | ✓ xelement_kit light/shadow | ✓ strong | ✓ Playwright |
| **AlpineComponent** | ✓ | ✓ `/alpine` | ✓ attr matrix + browser toggle | ✓ |
| **HTMX attrs** | ✓ | ✓ kit `/htmx` | ✓ strong | partial (afterSwap in harness) |
| **HTML `<slot>` + shadow projection** | ✓ tags + WebComponent demos | ✓ shadow gallery | ✓ browser slotAssigned | ✓ |
| **`Slots` / `WebComponentSlot` helpers** | ✓ `ux_dom.slots` | ✓ kit `/slots` | ✓ render smoke | limited |
| **Jinja tags (`For`/`If`/`Block`/…) ** | ✓ `ux_dom.dom.src.jinjatags` | ✓ kit `/jinja` | ✓ `TestJinja` + kit | n/a (server HTML) |
| **`JinjaElement` class** | thin wrapper | documented | smoke | n/a |

## Alpine.js

**Python:** `AlpineElement` (requires `x-data`), `AlpineComponent` (`x-data` + `x-tagname`).

**Browser:** load Alpine CDN **and** `x_element.js`. Runtime calls `Alpine.initTree` after upgrade.

**Opt-in helpers:** `ux_dom.alpinejs` (`DataSet`, `dataset_*`) merge `x-data` / `@…` / `:…`
attributes onto children. `import ux_dom` does not load it.

Two `x-data` on one element (a `Fragment` or `DataSet` and its child tag) are merged if both are a dict or a
JSON object. Anything else, such as `dropdown()`, cannot be merged and raises.

```python
from ux_dom.dom import div, template
from ux_dom.dom.htmlelement import AlpineComponent

class Toggle(AlpineComponent):
    def render(self, tag_name: str = "toggle"):
        return template(
            div(
                **{"x-data": "{ on: false }", "@click": "on = !on"},
            ),
            **{"x-tagname": tag_name},
        )
```

**See:** [XELEMENT.md](XELEMENT.md), `examples/xelement_kit/app/routes/alpine.py`,  
`tests/02_document_plugins/test_xelement_runtime.py`, `tests/06_browser/test_xelement_browser.py`.

## HTMX

**Python attrs:** `hx_get`, `hx_post`, `hx_target`, `hx_swap`, `hx_trigger`, `hx_on_*` → cleaned to HTMX dialect by `Tags.clean_attribute` (`ux_dom.dom.src.ext`).

`hx_on_click` is `hx-on:click`. For an event of htmx itself write two underscores: `hx_on__after_request` is
`hx-on::after-request`, htmx's short form of `htmx:after-request`.

**Attributes only:** ux-dom ships no htmx script, request middleware or route helpers.
Load htmx yourself and branch on the `HX-Request` header in your route; live
transport is ux-channel.

**With XElement:** after swap, `x_element.js` listens for `htmx:afterSwap` and scans new `x-tagname` definitions.

```python
button("Load", hx_get="/partial", hx_target="#panel", hx_swap="innerHTML")
```

**See:** `examples/xelement_kit/app/routes/htmx.py`,
`tests/02_document_plugins/test_hypermedia_surface.py`.

## Jinja

Two layers:

1. **Jinja tag DSL** — `from ux_dom.dom.src.jinjatags import For, If, Block, Var, …`  
   Build trees that render to Jinja source; call `node(**context)` / `render_jinja` to expand.
   Only the Jinja tags, `raw()` and `Markup` controls are template code. Text, attribute names and
   values, `lazy()` results and `ReactiveComponent` content are data, so their braces show as text.
   String HTML in a tree is data too. The text of `sanitize_html()` is not safe as a template: do not
   pass it to `render_jinja`, alone or in `raw()`.
   A class with its own `_render` that writes text itself is not covered: put the text in a child.
2. **`JinjaElement`** — Component that delegates to `render_jinja` when called with options.
   A string it gets is data: write the template with the tags or `raw()`.

```python
from ux_dom.dom import li
from ux_dom.dom.src.jinjatags import For, Var

tpl = For("name in names", li(Var("name")))
html = tpl(names=["a", "b"])  # expanded HTML string/tree
```

Safety model:

- Rendering uses a **sandboxed, autoescaped** Jinja environment. Context values
  (`names=[...]`) are text: `<img onerror>` comes out as `&lt;img …`.
- Only the tag DSL (`For`, `If`, `Var`, …) produces template code. `{` / `}` in
  ordinary text children and string attribute values are user data; they are
  emitted as `&#123;` / `&#125;` (inside `script` and `style` as `{` / `}`) and
  never evaluated. Use `raw()` for a
  hand-written Jinja fragment inside a tree.
- An address from a variable gets the check of a plain value. `a(href=Var("u"))`
  adds a filter of its own, so `render_jinja` checks the finished text: every
  [URL attribute](../security/ATTRIBUTES.md), `srcset`, `style`, and the values
  of SVG animations. A refused address becomes `about:invalid#ux-dom-unsafe-url`.
  In `hx-get` and the other same-origin attributes a variable cannot carry
  `cross_origin(...)`; write such an address as a plain value. If you render the
  tree with a Jinja environment of your own, the filter is not there.

**See:** `tests/01_core/test_ux_dom.py::TestJinja`,
`tests/07_resilience/test_jinja_and_string_nonce.py`, kit `/jinja`.

## Slots

| Mechanism | Use |
|-----------|-----|
| HTML `<slot>` / `slot(name=…)` in a **WebComponent** template | Standard projection |
| `ux_dom.slots.Slots` | Declarative multi-named slots + optional CSS list |
| `ux_dom.slots.WebComponentSlot` / `x_slot` | Alpine-assisted dynamic slot list (advanced) |

Prefer plain `WebComponent` + `slot()` for new code (clearer, matches `x_element.js`).

**See:** `examples/xelement_kit/.../shadow_dom.py`, `/slots`.

## Web Components (summary)

```
CustomElement  → light DOM   → x-tagname
WebComponent   → shadow DOM  → x-tagname + shadowroot
AlpineComponent→ + Alpine    → x-tagname + x-data
Runtime        → x_element.js
```

Full guide: [XELEMENT.md](XELEMENT.md).

## Browser coverage

```bash
# Static XElement fixture (no server)
node tests/browser/x_element_harness.mjs

# Live xelement_kit (pytest boots uvicorn)
python -m pytest tests/06_browser/test_kit_browser_deep.py -v
# or manually:
# KIT_URL=http://127.0.0.1:8766 node tests/browser/kit_browser_suite.mjs
```

Screenshots: `screenshots/kit/*.png` · report: `screenshots/kit/browser-report.json`

Covers: light DOM upgrade+click, shadow roots+slots, Alpine toggle, HTMX swap re-upgrade, slots demo, WC, Jinja, mobile viewport.
