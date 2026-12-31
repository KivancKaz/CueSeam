import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cueseam as app


class CLI(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parent / "examples"
        self.args = [str(self.root / "interview.srt"), str(self.root / "keep.json")]
        self.out = io.StringIO()
        self.ctx = contextlib.ExitStack()
        self.addCleanup(self.ctx.close)
        self.ctx.enter_context(contextlib.redirect_stdout(self.out))
        self.ctx.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.path = Path(self.ctx.enter_context(tempfile.TemporaryDirectory())) / "out.srt"

    def test_demo(self):
        self.assertEqual(app.main(self.args + ["--out", str(self.path), "--check"]), 1)
        self.assertEqual(json.loads(self.out.getvalue())["duration_ms"], 4100)
        self.assertEqual(len(app.parse(self.path.read_text(encoding="utf8"))), 4)

    def test_protect(self):
        self.path.write_bytes(b"keep")
        self.assertEqual(app.main(self.args + ["--out", str(self.path)]), 2)
        self.assertEqual(self.path.read_bytes(), b"keep")

    def test_bad_data(self):
        for data in ("null", "[1]", "[[1]]", "[[0,1,2]]", "[[0,true]]", "{"):
            self.path.write_text(data, encoding="utf8")
            self.assertEqual(app.main([self.args[0], str(self.path)]), 2)

    def test_clean(self):
        self.path.write_bytes(b"[[0,5500]]")
        self.assertEqual(app.main([self.args[0], str(self.path), "--check"]), 0)
