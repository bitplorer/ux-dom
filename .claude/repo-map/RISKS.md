# ux-dom repo map: risks

Ranked by blast radius times likelihood.

## Security boundary: the HTML sanitizer
<!-- mapped: 23dcbe1 | paths: src/ux_dom/dom/src/parse_html.py, src/ux_dom/dom/src/html_string.py, src/ux_dom/response/sanitize.py, tests/06_browser/test_tree_construction_browser.py, tests/browser/parse_roundtrip_harness.mjs, .github/workflows/pytest.yml -->

The main security boundary of ux-dom. Every untrusted HTML string goes through
it: string children of a `Component` / `defHTML` (src/ux_dom/dom/src/html_string.py:934),
`_sanitized_html` (:969) and `sanitize_html` / `sanitize_html_stream`
(src/ux_dom/response/sanitize.py:44,58). It parses with an HTML5 tree builder
(src/ux_dom/dom/src/parse_html.py) and keeps `_ALLOWED_TAGS` (html_string.py:267)
plus safe attributes (docs/security/ATTRIBUTES.md).

- Depth cap: `MAX_TREE_DEPTH = 512` (parse_html.py:429, enforced at :547) mirrors
  Chromium's `kMaximumHTMLParserDOMTreeDepth`: past 512 levels an element goes to
  the current node's parent, as in the browser (parse_html.py:421-428).
- Proof that the tree we sanitize is the tree the browser builds: only the
  Chromium round-trip tests in tests/06_browser/test_tree_construction_browser.py
  (`test_parsed_tree_is_chromiums`, `test_sanitized_output_parses_to_the_same_dom`,
  which includes the DEEP depth-cap snippets), run by
  tests/browser/parse_roundtrip_harness.mjs. CI runs them with
  `UX_DOM_REQUIRE_BROWSER=1`, so a missing toolchain fails instead of skipping.
  At 23dcbe1 they run on ubuntu-latest only; after #142 they run on
  ubuntu-latest, windows-latest and macos-latest.
- Any change to parse_html.py, html_string.py or sanitize.py must keep those
  browser tests green on every OS. The Python-only tests (tests/07_resilience/test_html_*)
  do not prove browser parity.

## Top risks (ranked)
<!-- mapped: 23dcbe1 | paths: src/ux_dom/**, scripts/**, tests/**, .github/workflows/** -->

R1. FIXED by #142 (`system()` removed). `dom_util.system(cmd)` ran
  `subprocess.Popen(cmd, shell=True)` (src/ux_dom/dom/src/utils/dom_util.py:77-85),
  public through the `ux_dom.dom` star export (:37), with no caller.

R2. FIXED by #142 (UTF-8 everywhere; `Tags.save` writes bytes). Locale-dependent
  file I/O: `Tags.save` (src/ux_dom/dom/src/ext.py:1009,1012,1015),
  `Component._from_file` (src/ux_dom/dom/src/component.py:390), `include()`
  (src/ux_dom/dom/src/utils/dom_util.py:71). On Windows (cp1252) non-ASCII HTML
  raised UnicodeEncodeError.

R3. FIXED by #142 (`.gitattributes` `* text=auto eol=lf`). CRLF on Windows:
  `codemap.py` hashes its own raw bytes (scripts/codemap.py:236-240) into
  `index.json`, so `--check` and tests/04_production/test_codemap.py:51,55,90-95
  failed on autocrlf checkouts.

R4. FIXED by #142 (pytest matrix ubuntu, windows, macos). CI was ubuntu only
  (.github/workflows/pytest.yml:9,42). The first 3-OS run also fixed: bare
  subprocess envs without SYSTEMROOT (tests/07_resilience/test_f16_ux_valio_elements.py:50-57,
  tests/07_resilience/test_htmx_alpine_opt_in.py:26-33), locale-decoded CLI help
  (tests/03_routing_cli/test_dx_cli.py:121-133), `codemap --claims` on macOS/Windows
  temp paths, and the round-trip harness crashing Windows' renderer on DEEP
  (it now reads `innerText` only up to 100 levels).

R5. `Tags.save` with no folder defaults to `<package>/dom/src/static`
  (src/ux_dom/dom/src/ext.py:975): writes into the installed package.

R6. `Document._runtime_common_head_body` swallows dedupe errors
  (src/ux_dom/settings/document.py:259).

## Untested / dead
<!-- mapped: 23dcbe1 | paths: src/ux_dom/**, tests/** -->

- At 23dcbe1 `system`, `include`, `Tags.save` have no tests. #142 removes
  `system` and adds tests/07_resilience/test_cross_os_io.py for the others.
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
