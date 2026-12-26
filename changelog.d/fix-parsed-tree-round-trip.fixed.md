- **Fix: ``str()`` of a parsed tree keeps empty elements and carriage returns.**
  A lone ``</p>`` or a ``<title/>`` printed self-closing, which HTML ignores, so
  what followed moved into it. It now prints with its end tag. A CR from
  ``&#13;`` prints as ``&#13;`` and no longer reads back as an LF.
