- **Security: ``str()`` of a parsed tree escapes attribute values and text.**
  A tree from ``parse_html.tokenize_html`` printed decoded values as they were, so
  escaped text or a quote in a value came back as markup. Text of raw text
  elements (``script``, ``style``, ...) stays as written. ``SafeHTML`` and
  ``sanitize`` were not affected.
  An end tag ``</p>`` alone prints ``<p></p>``, no longer ``<p/>``.
