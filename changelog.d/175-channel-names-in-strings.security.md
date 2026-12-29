- **Security: string HTML loses `data-channel-*`, `data-sse-*` and `data-ws-*`
  attributes.** Controls and live regions come from trees, or from markup you mark as trusted with
  `raw()` / `Markup`. A plain string that holds one keeps its text only.
