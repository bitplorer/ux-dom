"""File I/O is UTF-8 on every OS, ``system`` never runs a shell, and the repo
checks out with LF so the code map's self-hash matches on Windows."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Outside ASCII and outside cp1252, so a locale codec cannot round-trip it.
PAYLOAD = "ünï 日本 ✓"

# Runs in a child with UTF-8 mode off and a non-UTF-8 locale (C on POSIX,
# cp1252 on a Western Windows), so any open() without encoding= breaks.
CHILD = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from ux_dom import Component
    from ux_dom.dom import div, include

    payload, tmp = sys.argv[1], Path(sys.argv[2])

    page = tmp / "page.html"
    div(payload).save(file_or_dir=page)
    assert payload in page.read_bytes().decode("utf-8")
    div(payload).save(file_or_dir=page)  # unchanged: read-back path
    div(payload + "!").save(file_or_dir=page)  # changed: rewrite path
    assert payload + "!" in page.read_bytes().decode("utf-8")

    src = tmp / "src.html"
    src.write_bytes(f"<p>{payload}</p>".encode("utf-8"))

    class Page(Component):
        def render(self):
            return src

    assert payload in Page().__render__()
    assert payload in str(include(src))
    print("ok")
    """
)


class TestUtf8FileIO(unittest.TestCase):
    def test_save_from_file_include_ignore_locale(self):
        env = {
            **os.environ,
            "PYTHONPATH": str(ROOT / "src"),
            "PYTHONUTF8": "0",
            "PYTHONCOERCECLOCALE": "0",
            "LC_ALL": "C",
        }
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, "-c", CHILD, PAYLOAD, tmp],
                env=env,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        self.assertEqual(proc.stdout.strip(), "ok")


class TestSystemTakesArgv(unittest.TestCase):
    def test_shell_string_is_refused(self):
        from ux_dom.dom import system

        with self.assertRaises(TypeError):
            system("echo hi")

    def test_arguments_reach_the_program_verbatim(self):
        from ux_dom.dom import system

        arg = "a; echo pwned && echo $HOME %PATH% | x"
        out = system([sys.executable, "-c", "import sys; print(sys.argv[1])", arg])
        self.assertEqual(out.strip(), arg)

    def test_stdin_is_piped(self):
        from ux_dom.dom import system

        code = "import sys; print(sys.stdin.read().upper())"
        self.assertEqual(system([sys.executable, "-c", code], b"abc").strip(), "ABC")


class TestLineEndings(unittest.TestCase):
    def test_text_files_check_out_lf(self):
        out = subprocess.run(
            ["git", "check-attr", "text", "eol", "--", "scripts/codemap.py"],
            cwd=ROOT,
            capture_output=True,
            encoding="utf-8",
            check=True,
        ).stdout
        self.assertIn("text: auto", out)
        self.assertIn("eol: lf", out)


if __name__ == "__main__":
    unittest.main()
