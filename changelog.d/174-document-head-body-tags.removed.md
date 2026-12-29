- **`document(..., head=, body=)` takes tags only.** A string or a `dict` raises
  `TypeError`; it used to become the URL or attributes of a `<script>` or
  `<link>`. Write `script(src=...)` or `link(href=..., rel="stylesheet")`.
