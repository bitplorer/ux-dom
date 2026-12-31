- **A function as an attribute raises `TypeError`.** `button(onclick=save)` wrote
  `<function save at 0x...>` into the page; now the error names the attribute and the
  function. A callable object with its own `__str__` is written as before.
