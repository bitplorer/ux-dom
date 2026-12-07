# ux-dom repo map: API

Public, internal and external API. Paths under `src/ux_dom/` unless stated.

## Public API: Python
<!-- mapped: 23dcbe1 | paths: src/ux_dom/__init__.py, src/ux_dom/*/__init__.py, src/ux_dom/dom/src/** -->

- `ux_dom` (no `__all__`): `Document` (settings/document.py:38), `SlotElement`,
  `x_slot`, `WebComponentSlot`, `Slots`, `Component`, `Fragment`,
  `MergeClassAttribute`, `ReactiveComponent` (__init__.py:54-59), `Csp` (:62),
  `Channel` = `UxChannelRuntime` (:63), `XElement` = `XElementRuntime` (:64), `__version__` (:66).
- `ux_dom.dom`: star re-export of htmlelement, htmldocument, icons, jinja and
  dom/src/* (`Tags`, single/double tags and templates, `StyleTags`,
  `PlaceholderTag` ext.py:48; CSS tags csstags.py:10; SVG and HTML tags; `dom_tag`,
  `attr`, `get_current` dom_tag.py:28; `StringToHTML`, `defHTML` html_string.py:56;
  dom_util `__all__` dom/src/utils/dom_util.py:35-63 incl. `include`, `system` (removed by #142),
  `escape`, `raw`, `lazy`, `safe_attr_value`). Explicit seam: `Component`,
  `dom_tag`, `escape`, `raw` (dom/__init__.py:36-38).
- `Tags.save(file_name, folder_name, current_dir, file_or_dir)` (dom/src/ext.py:962):
  renders and writes a file; returns the file name.
- `Component.from_file(name)` (dom/src/component.py:393): reads a file as the
  component's string child.
- `ux_dom.plugins` (plugins/__init__.py:45-73): `App`, `PluginHub`, `get_hub`,
  `set_hub`, runtimes, `Csp`, `CspPolicy`, `CspMiddleware`, policies, static
  contributions, nonce helpers, `dedupe_dom_nodes`.
- `ux_dom.response` (response/__init__.py:52-67): `sanitize_html`,
  `sanitize_html_stream`, `prepare_html_body`, `prepare_html_stream`,
  `extract_by_id`; `HTMLResponse` / `StreamingResponse` / decorators are `None`
  without starlette (:42-50).
- `ux_dom.ui` (ui/__init__.py:84): tokens + components; catalog `list_components`
  (ui/catalog.py:331).

## Public API: CLI
<!-- mapped: 23dcbe1 | paths: src/ux_dom/cli/** -->

`uxdom` (cli/cli.py:18, `no_args_is_help`):
- `doctor --path --json` (:28), `lint --path` (:46),
- `profile --out --rounds --warmup --profile-rounds --json` (:61),
- `dashboard --out --rounds --warmup --profile-rounds` (:83),
- `add KIND NAME --xe-kind --force` (:100), KIND in component | xelement | ui,
- `ui --channel` (:137).

## Public API: env, URLs, files
<!-- mapped: 23dcbe1 | paths: src/ux_dom/** -->

- Env: `UX_DOM_PARALLEL`, `UX_DOM_MAX_WORKERS`, `UX_DOM_PARALLEL_MIN_ITEMS`,
  `UX_DOM_TREE_LOCKS` (dom/src/concurrency.py:87-90); `UI_DOM_PRETTY_STREAM`
  (dom/src/ext.py:767); `DEBUG` in `Csp.auto()` (plugins/csp.py:640).
- URLs: `/ux-dom/static/x_element.js` (plugins/runtime.py:10-11),
  `/ux-pkg/<name>/static/<file>` (plugins/package_static.py:54),
  `/ux-channel/static/<file>` (:152-173). Exact-path GET/HEAD only (plugins/safe_static.py:229).
- Files written: `add` stubs (cli/adders.py), UI kit copies (ui/copy.py),
  dashboard/profile reports (cli/dashboard.py:140-142, profiling.py:216,251-254),
  `Tags.save` output (dom/src/ext.py:1009-1016). All but `Tags.save` pass utf-8.

## Internal API
<!-- mapped: 23dcbe1 | paths: src/ux_dom/** -->

- Document -> runtimes -> `plugins.dedupe.dedupe_dom_nodes` (settings/document.py:255-258)
  -> `plugins.csp.stamp_nonce` (:322) -> `dom.htmldocument.HtmlDocument` (:406).
- Serialize: `dom_tag.__render__` -> `_render` (dom/src/dom_tag.py:824,891);
  `ext.Tags._walk_render_tokens` -> `_iter_pretty_stream` (dom/src/ext.py:863,754).
- Strings: `Component._string_child` -> `defHTML` (dom/src/component.py:413);
  `_sanitized_html` (dom/src/html_string.py:969) used by response/sanitize.py:55,
  dom/src/utils/dom_util.py:696, ui/channel_bridge.py:68.
- Static: `Document.mount` / `hub.App.build` -> `collect_served_files` ->
  `require_safe_static` (plugins/safe_static.py:207,301; plugins/hub.py:150-163).
- Response: `HTMLResponse.render` -> `prepare_html_body` (response/starlette.py:75,
  response/serialize.py:191); `StreamingResponse` -> `prepare_html_stream` (:233).

## External usage
<!-- mapped: 23dcbe1 | paths: pyproject.toml, src/ux_dom/** -->

| Dep | Version | Used in |
|---|---|---|
| Jinja2 | >=3.1.6,<4 | dom/src/ext.py:27 (`htmlsafe_json_dumps`), dom/src/jinjatags.py:13 (SandboxedEnvironment) |
| MarkupSafe | >=2.0,<4 | dom/src/ext.py:28 |
| marko | >=2,<3 | dom/src/component.py:26 |
| typer | >=0.12,<1 | cli/cli.py:16 |
| ux-valio | git 4982d80c | elements/*.py:11 |
| starlette (extra fastapi) | via fastapi | response/starlette.py:17-19; plugins/safe_static.py:241 lazy |
| fastapi (extra) | >=0.115 | plugins/safe_static.py:244 lazy fallback |
| ux_channel (optional) | not declared | plugins/runtime.py:86-96, cli/doctor.py:134 lazy |

Known dependent: ux-compose (pins ux-dom by SHA; `ux_compose.dom` re-exports tags).
