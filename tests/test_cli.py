import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CompilerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)
        self.path.chmod(0o755)

    def run_cli(self, *args):
        if image := os.getenv("TEST_IMAGE"):
            cmd = ["docker", "run", "--rm", "--network=none", "--read-only",
                   "--cap-drop=ALL", "--security-opt=no-new-privileges",
                   "--tmpfs=/tmp:rw,nosuid,nodev,size=256m", "--pids-limit=64",
                   "--memory=2g", "-v", f"{self.path}:/work:ro", image]
        else:
            cmd = [sys.executable, "-I", str(ROOT / "compiler.py")]
        return subprocess.run(cmd + list(args), cwd=self.path, capture_output=True, timeout=90)

    def check_error(self, code, *args):
        result = self.run_cli(*args)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, b"")
        error = json.loads(result.stderr)
        self.assertEqual(error["error"], code)
        return error

    def test_document(self):
        (self.path / "latexmkrc").write_text('die "unexpected rc";')
        (self.path / "body.tex").write_text(r"\CJKunderline{中文} $x^2$ \tikz\draw (0,0)--(1,1);")
        (self.path / "main.tex").write_text(r"""
\documentclass{article}
\usepackage{xeCJK,xeCJKfntef,tikz}
\setCJKmainfont{FandolHei-Regular.otf}
\begin{document}
\ifnum\shellescape=0\else\errmessage{shell escape enabled}\fi
\input{body}
\end{document}
""")
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith(b"%PDF-"))
        self.assertTrue(result.stdout.rstrip().endswith(b"%%EOF"))
        self.assertFalse((self.path / "main.log").exists())

    def test_error_location(self):
        (self.path / "bad.tex").write_text("\\documentclass{article}\n\\unknownPrivateCommand\n")
        self.assertEqual(self.check_error("compilation_failed", "bad.tex"),
                         {"error": "compilation_failed", "file": "bad.tex", "line": 2})

    def test_missing(self):
        self.check_error("missing_entrypoint")

    def test_invalid_name(self):
        self.check_error("invalid_entrypoint", "../main.tex")
        self.check_error("invalid_entrypoint", "-shell-escape.tex")

    def test_symlink(self):
        (self.path / "main.tex").symlink_to("/etc/passwd")
        self.check_error("invalid_file")

    def test_oversized_input(self):
        with (self.path / "main.tex").open("wb") as stream:
            stream.truncate(33 * 1024 * 1024)
        self.check_error("input_too_large")
