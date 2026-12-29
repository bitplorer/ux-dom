- **Security: a `dict` child raises `TypeError`.** It used to set attributes, so
  data in a child position could do so too. This holds for `tag({...})`,
  `add({...})` and a `dict` inside a list. Write `tag(**attrs)` or
  `tag["name"] = value`.
