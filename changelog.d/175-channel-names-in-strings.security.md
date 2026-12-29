- **Security: string HTML loses `data-channel-*` attributes.** Controls and live
  regions of ux-channel come from trees, or from markup you mark as trusted with
  `raw()` / `Markup`. A plain string that holds one keeps its text only.
