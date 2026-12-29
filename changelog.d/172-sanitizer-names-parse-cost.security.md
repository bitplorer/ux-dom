- **Security: string HTML keeps only attribute names it allows.** The name that
  the sanitizer checks is now the name that is written. The shorthands of the
  Python API no longer apply to names from a string.
- **Security: the work for nested `<svg>` / `<math>` is bounded.** Rendering and
  `sanitize_html` now take time in line with the size of the page, however
  deep the elements are nested.
