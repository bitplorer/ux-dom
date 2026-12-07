# ux-dom repo map: overview and architecture

Read this before changing code. Each section carries a stamp: the short SHA
of `origin/main` it was mapped at and the paths it covers. If `git diff
<sha> -- <paths>` is not empty, re-map that section before trusting it.
Citations are `path:line` at the stamped SHA. Paths under `src/` drop the
`src/ux_dom/` prefix where the table says so.

Freshness: whole map mapped at `23dcbe1` (origin/main, 2026-12-07).
Check: `git diff --name-only 23dcbe1..HEAD`.

## Purpose and stack
<!-- mapped: 23dcbe1 | paths: pyproject.toml, AGENTS.md, src/ux_dom/__init__.py -->

- Purpose: the render specialist of the UX stack. Owns HTML/CSS/JS tag trees,
  `Document`, serialize (`__render__` / `__async_render__`), CSP stamp, package
  static, the pure-dom `uxdom` CLI and the optional UI kit. Does not own Intent /
  Cap / wire (ux-channel), behavior (ux-behavior), motion IR, or the product CLI
  (ux-compose) (AGENTS.md:10-20, ADR docs/adr/0003-layer-boundary.md).
- Python `>=3.14,<3.15` (pyproject.toml:35). Version 0.2.0 (pyproject.toml:3,
  src/ux_dom/__init__.py:66). Build backend poetry-core.
- Runtime deps: Jinja2, MarkupSafe, marko, typer, ux-valio pinned to git SHA
  `4982d80c` (pyproject.toml:36-43). Extra `fastapi` (pyproject.toml:48-51).
- Dev group: black, mypy, ruff, uvicorn, starlette, fastapi, deptry, pipdeptree,
  httpx. Test group: pytest, pytest-asyncio, toml, types-toml, hypothesis
  (pyproject.toml:53-69; test group from :64).
- Upstream: ux-compose pins ux-dom by SHA (ux-compose pyproject.toml:24).

## Entry points
<!-- mapped: 23dcbe1 | paths: pyproject.toml, src/ux_dom/__main__.py, src/ux_dom/cli/**, src/ux_dom/__init__.py -->

| Entry | Where |
|---|---|
| `uxdom` console script | `ux_dom.cli:app` (pyproject.toml:72) -> Typer app src/ux_dom/cli/cli.py:18 |
| `python -m ux_dom` | src/ux_dom/__main__.py |
| Library | `ux_dom` top level (no `__all__`; star imports src/ux_dom/__init__.py:51-66) |
| Tags | `ux_dom.dom` (src/ux_dom/dom/__init__.py) |
| Response adapters | `ux_dom.response` (src/ux_dom/response/__init__.py:52-67) |

## Build / test / lint commands
<!-- mapped: 23dcbe1 | paths: .github/workflows/pytest.yml, scripts/**, pyproject.toml -->

- Install: `poetry install --with dev,test` (pytest.yml:24-25). Locally on
  Windows: `uv venv .venv --python 3.14`, then `VIRTUAL_ENV=.venv poetry install --with dev,test`.
- Tests: `python -m pytest tests/ -q` (AGENTS.md "Tests"); pytest config at
  pyproject.toml:78-84 (`pythonpath = src . tests`, `asyncio_mode=auto`, all
  DeprecationWarnings ignored).
- Code map freshness: `python scripts/codemap.py --check` (pytest.yml:27-28);
  regenerate with `python scripts/codemap.py`. Shards live in
  docs/internals/codemap/ (pyproject.toml:122-148). Any src edit can stale them.
- Changelog: every PR adds `changelog.d/<slug>.<type>.md`, type in
  added|changed|deprecated|removed|fixed|security, content `- ` bullets
  (scripts/changelog.py:17-19,45-53); CI runs `--check` (pytest.yml:54-55).
- Lint/type (CI `quality` job): `ruff check src/ux_dom --select F401,F841,F811,E9,F821`,
  `mypy src/ux_dom --ignore-missing-imports` (pytest.yml:50-53). black is excluded
  in CI (pytest.yml:37-39) but runs in scripts/quality.sh:10.
- Browser tests: `npm ci --prefix tests/browser` + Playwright Chromium
  (pytest.yml:29-32); `UX_DOM_REQUIRE_BROWSER=1` turns a missing toolchain into a
  failure instead of a skip (tests/browser_gate.py:34-40).
- CI matrix: ubuntu-latest only (pytest.yml:9,42).

## Laws
<!-- mapped: 23dcbe1 | paths: AGENTS.md, docs/adr/*, pyproject.toml -->

1. Layer hard cut (AGENTS.md:10-20): no product CLI, Intent/Cap, transport, HTMX
   runtime, motion IR in this tree (AGENTS.md:38-47).
2. ADR 0004: no compatibility shims, aliases or tombstones before first release;
   removed names are deleted with callers, `*_absent` tests in tests/07_resilience lock it.
3. Extras carry only packages src imports (ADR 0003 rule 2; pyproject.toml:45-47;
   tests/07_resilience/test_extras_match_imports.py).
4. Codemap layers and layer rules (pyproject.toml:166-195): `dom` may import only `support`;
   allowed cycle `dom_tag <-> utils.dom_util` (pyproject.toml:146).
5. The HTML sanitizer is the main security boundary; its browser-parity proof is
   the Chromium round-trip suite (RISKS.md, "Security boundary").
6. Docs: nested paths only, relative markdown links must resolve
   (tests/04_production/test_docs_integrity.py:56-78).

## Module list: src/ux_dom
<!-- mapped: 23dcbe1 | paths: src/ux_dom/** -->

| Module | Job |
|---|---|
| `__init__.py` | Facades: Document, slots, Component/Fragment/ReactiveComponent, Csp, `Channel`=UxChannelRuntime, `XElement`=XElementRuntime (:51-66) |
| `settings/document.py` | `Document` dataclass: `use`/`using`/`copy`, `__call__` -> HtmlDocument, `mount` (:74,136,156,339,368) |
| `dom/htmldocument.py` | `HtmlDocument.render` doctype/html/head/body (:259) |
| `dom/src/dom_tag.py` | Tag core: context manager build, `add`, `__render__`, `__async_render__`, `_render` (:206,370,824,848,891) |
| `dom/src/ext.py` | `Tags` (pretty stream, `save()` to file :962), Single/Double tags and templates, `StyleTags`, `PlaceholderTag` |
| `dom/src/component.py` | `Component(ext.Tags)`, `Fragment`, `MergeClassAttribute`, `ReactiveComponent`, markdown kwarg, `from_file` (:70,393,421,599) |
| `dom/src/htmltags.py`, `svgtags.py`, `csstags.py`, `jinjatags.py` | Tag classes; Jinja via SandboxedEnvironment (jinjatags.py:205) |
| `dom/src/parse_html.py`, `html_string.py` | HTML parser to AST, `StringToHTML`, `defHTML`, `_sanitized_html` (html_string.py:714,934,969) |
| `dom/src/utils/dom_util.py` | escape/raw/attr checks, URL safety; `include` (:66) helper; `system` (:77) is removed by #142 |
| `dom/src/concurrency.py`, `concurrency.py` | `render_parallel`, tree locks, env-tuned pool |
| `plugins/csp.py` | Nonce, `CspMiddleware` (:507), `Csp` plugin (:568), `stamp_tree`/`stamp_nonce` (:198,235) |
| `plugins/safe_static.py`, `package_static.py`, `runtime.py` | Exact-path static routes, package resources, XElement / Channel runtimes |
| `plugins/hub.py`, `dedupe.py`, `shell.py`, `contribution.py` | Plugin hub `App.build`, script dedupe, shell fragments |
| `response/` | `sanitize_html(_stream)`, `prepare_html_body/stream`, Starlette `HTMLResponse`/`StreamingResponse` |
| `cli/` | Typer: doctor, lint, profile, dashboard, add, ui |
| `ui/` | Optional component kit, catalog, `copy_component` |
| `elements/`, `alpinejs/`, `slots/` | ux-valio inputs, Alpine dataset, slot elements |
| `scripts/` | `x_element.js` package resource |
| `profiling.py` | latency / cProfile / speedscope reports |

## Architecture
<!-- mapped: 23dcbe1 | paths: src/ux_dom/settings/**, src/ux_dom/dom/**, src/ux_dom/plugins/**, src/ux_dom/response/** -->

```
Document(head, body).use(XElement(), Csp.auto())        settings/document.py:74,136
   | __call__(page)                                     :368
   |   runtimes artifacts/head/body + hub fragments     :227
   |   dedupe_dom_nodes (errors swallowed)              :255-259
   |   stamp_nonce if a nonce is bound                  :322
   v
HtmlDocument  --__render__-->  dom_tag._render           dom_tag.py:824,891
          \--__async_render__--> token stream            dom_tag.py:848
                                     |
response/serialize.py prepare_html_body/stream (stamp_tree) :191,233
response/starlette.py HTMLResponse / StreamingResponse      :75,103
Document.mount(app): Csp middleware + require_safe_static    :339-365
```

- Single process library; no servers, no threads except the optional render pool
  (`UX_DOM_PARALLEL`, dom/src/concurrency.py:87-90).

## OS-specific code
<!-- mapped: 23dcbe1 | paths: src/ux_dom/**, tests/**, scripts/**, .github/workflows/** -->

State at 23dcbe1. #142 fixes every item below except `/tmp` and quality.sh
(see RISKS.md R1-R4).

- No `.gitattributes`: Windows autocrlf checks out CRLF; `codemap.py`'s generator
  hash is a raw-byte sha256 of itself (scripts/codemap.py:236-240), so the
  committed `index.json` mismatches on Windows.
- Files opened without `encoding=` (locale codec, cp1252 on Windows):
  dom/src/ext.py:1009,1012,1015; dom/src/component.py:390; dom/src/utils/dom_util.py:71.
- `dom_util.system` uses `shell=True` (dom/src/utils/dom_util.py:83); #142 removes it.
- Tests replacing the whole env (drop SYSTEMROOT): tests/07_resilience/test_f16_ux_valio_elements.py:50-57,
  tests/07_resilience/test_htmx_alpine_opt_in.py:26-33.
- `test_help_lists_commands` decodes child output with the locale codec
  (tests/03_routing_cli/test_dx_cli.py:121-133).
- `/tmp` hard-coded in tests/03_routing_cli/test_create_app_scaffold.py:34.
- scripts/quality.sh is POSIX sh.
