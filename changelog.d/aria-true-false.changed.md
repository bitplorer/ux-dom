- **`True` and `False` are texts on `aria-*`, `data-*`, `contenteditable`, `draggable`,
  `spellcheck` and `writingsuggestions` (#147).** `aria_expanded=True` renders `aria-expanded="true"`
  and `False` renders `aria-expanded="false"`; `None` omits the attribute. Before, `True`
  rendered `aria-expanded="aria-expanded"`, which is no valid value, `False` omitted it, and
  `None` wrote it without a value. To leave such an attribute out, pass `None`, not `False`.
