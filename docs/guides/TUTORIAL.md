# Tutorial — first render + product app

> **Diátaxis:** how-to · **Canonical:** `docs/guides/TUTORIAL.md` · **Layer:** ux-dom  
> Map: [INDEX.md](../INDEX.md).

Product lifecycle is **ux-compose**. This page is the render-layer walkthrough.

## 1. Product path (recommended)

```bash
pip install "ux-compose[serve] @ git+https://github.com/bitplorer/ux-compose.git"
uxcompose create-app hello --host auto --level auto
cd hello
uxcompose build
uxcompose serve dev app:asgi --port 8080
```

Page units live in `routes/`. `render()` returns ux-dom tag trees.

## 2. Pure Document (no product host)

```python
from ux_dom import Document, Component
from ux_dom import XElement, Csp
from ux_dom.dom import div, h1

document = Document(head=[], body=[]).use(
    XElement(), Csp.auto()
)
html = document(div(h1("Hi"))).__render__()
```

```bash
uxdom doctor
uxdom lint
```

## 3. Page routes (product — ux-compose)

```python
from pathlib import Path
from ux_compose.routing import DirectoryRoutes
from ux_compose.routing.adapters.fastapi import mount

core = DirectoryRoutes(
    Path(__file__).resolve().parent,
    base_directory="routes",
    fail_closed=True,
)
core.discover()
mount(core, app)
```

Or the composition root from create-app:

```python
from pathlib import Path
from ux_compose.build import build
from document import document

app, asgi, bundle = build(
    Path(__file__).parent,
    host="auto",
    live="auto",
    level=1,
    document=document,
)
```

## 4. Add a page unit

Product apps: add `routes/about.py` (stem matches class name). ux-compose
serves `GET /about` by instantiating the page unit and rendering it.

```python
from ux_dom import Component
from ux_dom.dom import div, h1, a

class About(Component):
    def render(self):
        return div(
            a("Home", href="/"),
            h1("About"),
        )
```

## 5. Custom element

```bash
uxdom add xelement Badge
```

## 6. Production posture

```bash
uxcompose build
uxcompose deploy --provider docker
```

See [CLI.md](CLI.md) · [ux-compose FLOW](https://github.com/bitplorer/ux-compose/blob/main/docs/FLOW.md).
