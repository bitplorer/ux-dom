- **Fix: ``Tags.save``, ``Component`` file children and ``include()`` read and
  write UTF-8.** They used the locale codec, so non-ASCII HTML broke on Windows
  (cp1252). ``.gitattributes`` checks text out with LF, so the code map's
  self-hash matches on Windows, and CI runs on Linux, Windows and macOS.
