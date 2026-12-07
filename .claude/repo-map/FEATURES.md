# ux-dom repo map: features and workflows

Feature -> source -> tests. Paths under `src/ux_dom/` unless they start with `tests/`.

## Feature index
<!-- mapped: 23dcbe1 | paths: src/ux_dom/**, tests/** -->

| Feature | Source | Tests |
|---|---|---|
| Tag tree + serialize | dom/src/dom_tag.py, ext.py, htmltags.py, svgtags.py | tests/01_core/test_render_phases.py, test_async_render_parity.py, test_pretty_stream.py, test_streaming_and_attrs.py, test_tree_ownership.py, test_public_dom_seam.py; tests/07_resilience/test_adversarial_render.py, test_attr_*.py |
| Components / Fragment / Reactive | dom/src/component.py | tests/01_core/test_component_capabilities.py, test_reactive_component.py, test_snippets_fragment.py; tests/07_resilience/test_markdown_render_kwarg.py |
| Render-to-file (`Tags.save`) | dom/src/ext.py:962-1017 | none at 23dcbe1 |
| Concurrency | dom/src/concurrency.py, concurrency.py | tests/01_core/test_concurrency_*.py, test_parallel_first_class.py; tests/05_chaos/test_tree_concurrency_safety.py |
| Parse + sanitize | dom/src/parse_html.py, html_string.py, response/sanitize.py | tests/07_resilience/test_html_parse_sanitizer.py, test_html_string_mxss.py, test_sanitized_stream.py, test_foreign_*.py; tests/05_chaos/test_parsing_chaos.py; tests/06_browser/test_sanitized_stream_browser.py |
| Document shell | settings/document.py, dom/htmldocument.py | tests/02_document_plugins/test_document_two_stage.py, test_document_using.py, test_document_plugins.py |
| CSP | plugins/csp.py | tests/02_document_plugins/test_csp_*.py; tests/07_resilience/test_jinja_and_string_nonce.py |
| Safe / package static | plugins/safe_static.py, package_static.py, runtime.py | tests/02_document_plugins/test_safe_static.py, test_package_static.py, test_xelement_runtime.py; tests/07_resilience/test_mount_fail_loud.py |
| Hub + dedupe | plugins/hub.py, dedupe.py, shell.py | tests/02_document_plugins/test_script_dedupe.py, test_app_composition.py |
| XElement JS runtime | scripts/x_element.js, scripts/__init__.py, slots/* | tests/02_document_plugins/test_auto_xelement_definitions.py; tests/06_browser/test_xelement_browser.py; tests/browser/*.mjs |
| UI kit | ui/*, ui/copy.py, ui/catalog.py | tests/02_document_plugins/test_ui_kit*.py, test_ui_battery.py; tests/06_browser/test_kit_browser_deep.py |
| ux-valio elements | elements/* | tests/07_resilience/test_f16_ux_valio_elements.py |
| Response adapters | response/serialize.py, response/starlette.py | tests/01_core/test_response_decorators.py, test_extract_by_id.py |
| Jinja tags | dom/src/jinjatags.py | tests/07_resilience/test_jinja_in_event_loop.py |
| CLI | cli/* | tests/03_routing_cli/test_dx_cli.py, test_cli_output_and_doctor.py, test_profile_dx.py, test_dashboard_dx.py |
| Code map / docs law | scripts/codemap.py, docs/** | tests/04_production/test_codemap.py, test_codemap_fixtures.py, test_docs_integrity.py |
| Changelog fragments | scripts/changelog.py, changelog.d/ | tests/04_production/test_changelog_fragments.py |
| Removal locks (ADR 0004) | n/a | tests/07_resilience/*_absent.py, test_dead_surface_removed.py |

## Workflows
<!-- mapped: 23dcbe1 | paths: src/ux_dom/settings/**, src/ux_dom/response/**, src/ux_dom/plugins/**, src/ux_dom/cli/**, src/ux_dom/ui/copy.py -->

1. Render a page: `Document(head=[...]).use(XElement(), Csp.auto())`
   (settings/document.py:74,136) -> `document(page)` (:368) -> `HtmlDocument`
   (dom/htmldocument.py:259) -> `__render__()` (dom/src/dom_tag.py:824).
2. Serve on Starlette/FastAPI: `document.mount(app)` (settings/document.py:339)
   adds `CspMiddleware` (plugins/csp.py:728) and `/ux-dom/static/x_element.js`
   via `require_safe_static` (plugins/safe_static.py:301-313); handler returns
   `StreamingResponse(document(page))` (response/starlette.py:103) ->
   `prepare_html_stream` (response/serialize.py:233) -> `__async_render__`.
3. `uxdom add ui button`: cli/cli.py:119 -> `copy_component` (ui/copy.py:99) ->
   copies deps + `tokens.py`, rewrites imports, writes `__init__.py`.
4. `uxdom doctor [--path] [--json]`: cli/doctor.py:65 checks Python, imports,
   x_element.js tokens, fastapi, ux_channel, project `app/main.py`; exit 1 if not ok.
5. `uxdom profile` / `dashboard`: cli/profile.py:14 / cli/dashboard.py:160 ->
   profiling.py `run_suite` (:220), writes `reports/p95` or `reports/dx`.
6. Save a tree to disk: `tag.save(file_name, folder_name | file_or_dir)`
   (dom/src/ext.py:962) renders and writes only if content changed.
