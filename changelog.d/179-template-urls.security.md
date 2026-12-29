- **Security: an address from a template variable is checked after it is filled
  in.** `render_jinja` gives every URL attribute, `srcset`, `style` and SVG
  animation value the check of a plain value; you add nothing. In `hx-get` and the
  other same-origin attributes, a variable can only hold a same-origin address.
- **Fix: braces in `script` and `style` stay braces in `render_jinja`.** They came
  out as entities, which a browser does not decode there.
