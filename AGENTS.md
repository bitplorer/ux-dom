# AGENTS.md — ux-dom

Orientation for humans and agents continuing this package.

**First-time:** [START_HERE.md](START_HERE.md). **Map:** [docs/INDEX.md](docs/INDEX.md).
**Repo map:** read `.claude/repo-map/` before changing code; re-map sections whose paths changed since the stamp.

Read [START_HERE.md](START_HERE.md) then [docs/INDEX.md](docs/INDEX.md) then
[docs/internals/SYSTEM.md](docs/internals/SYSTEM.md).

## Layer ownership (hard cut)

The UX stack is a **layered system of specialists**, not a monolith.

| Layer | Owns | Must **not** own |
|-------|------|------------------|
| **ux-dom** (this repo) | HTML/CSS/JS trees, `Document`, serialize, pure discovery, `uxdom`, package static | Intent, Cap, Result ops, MorphState, motion IR, product CLI, Tailwind CLI finder, app asset layout |
| **ux-channel** | Intent / Result / Cap / wire / peers / host runtime | HTML trees, CSS |
| **ux-behavior** | Product behavior, Morph/Ref, `@action`, validation | Raw HTML construction, wire codecs |
| **ux-motion** | Presence / transition plans as data (IR v1) | Product behavior, DOM construction |
| **ux-compose** | Author composition + product CLI (`uxcompose`) | Re-implementing any specialist |

Boundary with ux-compose (what stays, what moves, removal rule): [ADR 0003](docs/adr/0003-layer-boundary.md).

Do not invent a sixth product (`ux-app` is retired; see ux-behavior `KILL_UX_APP.md`).
Do not analogize this layer to React / Next / htmx as its identity.

## Single sources of truth

| Concern | Source |
|---------|--------|
| Browser files + tags | `Document.use` / contributions |
| Serialize | `__render__` / `__async_render__` |
| XElement runtime | `ux_dom/scripts/x_element.js` → `/ux-dom/static/x_element.js` |
| Product scaffold | **`uxcompose create-app`** (not `ux_dom.cli.scaffold`) |
| Optional UI kit | `ux_dom/ui/*` (`uxdom add ui`) |
| Public names | `src/ux_dom/__init__.py` |
| Docs map | [docs/INDEX.md](docs/INDEX.md) |

## What not to invent

- Product CLI on `uxdom` (`create-app`, `serve`, `deploy`, product `build`)
- A second document factory on `App`
- Dual-copy of library JS into `assets/js/` (package URL is SSoT)
- Intent / Cap / Result types in this package
- A second transport or HTMX runtime (htmx script, middleware, routes, WebSocket adapters): ux-channel owns transport; HTMX / Alpine support is attribute rendering only
- Motion IR or Channel codecs
- Flat `docs/XELEMENT.md` (nested paths only; see `tests/04_production/test_docs_integrity.py`)
- Compatibility shims / aliases / tombstones before the first release ([ADR 0004](docs/adr/0004-no-compat-shims-pre-release.md))

## Automation-first

| Need | Command |
|------|---------|
| New **product** app | `uxcompose create-app` |
| Product CSS minify | `uxcompose build` |
| Component / XElement / UI | `uxdom add …` |
| Pure-dom integrity | `uxdom doctor` |
| Product health | `uxcompose doctor` |
| Quality | `sh scripts/quality.sh` |

## Package ontology

| Package | Role |
|---------|------|
| `ux_dom` | Document, Component, runtimes |
| `ux_dom.dom` | Tags / serialize |
| `ux_dom` (top level) | XElement, Csp, Channel facades (over `ux_dom.plugins`) |
| `ux_dom.plugins` | Document contributions (not product App path) |
| `ux_dom.cli` | Pure-dom Typer CLI |
| `ux_dom.ui` | Optional kit |

## CLI spine

**Product:** `uxcompose create-app → build → serve → deploy`
**Pure-dom:** `uxdom doctor | lint | profile | add`
**CSS compiler:** `ux_compose.tailwind` / `uxcompose build`. **App folders:** `ux_compose.WebAssets`. This package keeps `className`, Document `<link>`, package static. It does not export `TailwindCommand` or `WebAssets`.

## Tests

```bash
python -m pytest tests/ -q
# docs links + nested-path law:
python -m pytest tests/04_production/test_docs_integrity.py -q
```

Broken relative markdown links are a defect. Archive is not citable as current law.
