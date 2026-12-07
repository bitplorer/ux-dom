# ux-dom repo map: risks

Ranked by blast radius times likelihood.

## Top risks (ranked)
<!-- mapped: 23dcbe1 | paths: src/ux_dom/**, scripts/**, tests/**, .github/workflows/** -->

R1. `dom_util.system(cmd)` runs `subprocess.Popen(cmd, shell=True)`
  (src/ux_dom/dom/src/utils/dom_util.py:77-85). Public through `ux_dom.dom` star
  export (:37). No caller in src or tests. Shell injection for any caller passing
  untrusted text.

R2. Locale-dependent file I/O. `Tags.save` opens without `encoding=`
  (src/ux_dom/dom/src/ext.py:1009,1012,1015); `Component._from_file`
  `read_text()` (src/ux_dom/dom/src/component.py:390); `include()`
  `open(f, "r")` without `with` (src/ux_dom/dom/src/utils/dom_util.py:71).
  On Windows (cp1252) non-ASCII HTML raises UnicodeEncodeError / mojibake.

R3. CRLF on Windows. No `.gitattributes`; `codemap.py` hashes its own raw bytes
  (scripts/codemap.py:236-240) into `index.json`, so `--check` and
  tests/04_production/test_codemap.py:51,55,90-95 fail on autocrlf checkouts.

R4. CI is ubuntu only (.github/workflows/pytest.yml:9,42); Windows/macOS breaks
  land unseen. Tests that replace the whole env drop SYSTEMROOT
  (tests/07_resilience/test_f16_ux_valio_elements.py:50-57,
  tests/07_resilience/test_htmx_alpine_opt_in.py:26-33); test_dx_cli decodes
  child output with the locale codec (tests/03_routing_cli/test_dx_cli.py:121-133).

R5. `Tags.save` with no folder defaults to `<package>/dom/src/static`
  (src/ux_dom/dom/src/ext.py:975): writes into the installed package.

R6. `Document._runtime_common_head_body` swallows dedupe errors
  (src/ux_dom/settings/document.py:259).

## Untested / dead
<!-- mapped: 23dcbe1 | paths: src/ux_dom/**, tests/** -->

- `system`, `include`, `Tags.save` have no tests.
- No TODO/FIXME/XXX in src.
- Coverage is not gated in CI (scripts/quality.sh runs it with `|| true`).

## Deps and config smells
<!-- mapped: 23dcbe1 | paths: pyproject.toml, tests/** -->

- `toml` / `types-toml` test deps used by one test only (tests/01_core/test_ux_dom.py:5).
- All DeprecationWarnings ignored (pyproject.toml:82-84).
- Allowed cycle `dom_tag <-> utils.dom_util` (pyproject.toml:146, issue #59).
- Env prefix drift: `UI_DOM_PRETTY_STREAM` vs `UX_DOM_*` (src/ux_dom/dom/src/ext.py:767).
- `/tmp` hard-coded in tests/03_routing_cli/test_create_app_scaffold.py:34.
- ~20 test `read_text()` calls without encoding (e.g. tests/03_routing_cli/test_dx_cli.py:64-65,
  tests/04_production/test_codemap.py:93).
