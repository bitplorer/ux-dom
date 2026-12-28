- **`True` and `False` give the words of the attribute on `translate` (`yes` / `no`), `autocomplete`,
  `autocapitalize`, `autocorrect` (`on` / `off`), SVG `focusable`, `hx-boost`, `hx-push-url`,
  `hx-replace-url`, `hx-history` and `hx-validate` (`true` / `false`) (#149).** Before, `True` rendered
  the name as the value, such as `translate="translate"`, and `False` omitted the attribute. To leave
  one out, pass `None`.
