- **Security: data in a tree is never Jinja code.** `render_jinja` now treats
  every attribute name and value, CSS rule values, string HTML, `lazy()` results
  and `ReactiveComponent` content as text, as it did for plain text. A template string for `JinjaElement` goes
  in `raw()`. Exports no longer change the tree
  while they run, so they need no lock.
- **Security: long or unusual text no longer breaks or slows a page.** Character
  references of any length decode as in a browser, the check of a `style` value
  is linear, the classes of custom elements from strings are bounded, and a lone
  surrogate is written as U+FFFD.
