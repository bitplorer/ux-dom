- **Fix: ``str()`` of a parsed tree keeps empty elements apart from what follows.**
  ``<title/>`` or ``<style/>`` printed self-closing, which HTML ignores on an
  element that is not void. It now prints with its end tag.
- **Fix: the HTML parser keeps raw text as written.** An unfinished reference
  (``&#``, ``&#62b``) in a script, an ``<iframe>``, a comment or a CDATA section
  got a ``;`` or became ``&amp;#``. A lone surrogate U+D800, which no UTF-8 page
  can hold, is read as U+FFFD.
