- **Fix: ``str()`` of a parsed tree keeps empty elements apart from what follows.**
  ``<title/>`` or ``<style/>`` printed self-closing, which HTML ignores on an
  element that is not void. It now prints with its end tag.
