"""CLI contract under a different cwd, Unicode paths and alternate encodings."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cueseam as app


class Portable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "İzmir ölçüm 1"
        self.dir.mkdir()
        self.report = self.dir / "özet veri.json"
        self.inputs()

    def invoke(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-I", str(Path(app.__file__).resolve()), *map(str, args)],
            cwd=self.dir, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        if code == 2:
            self.assertTrue(result.stderr)
            self.assertEqual(result.stdout, b"")
        else:
            self.assertEqual(result.stderr, b"")
        return result.stdout

    def test_version(self):
        output = self.invoke("--version").decode("ascii").strip()
        self.assertEqual(output, f"cueseam {app.__version__}")
        config = Path(__file__).with_name("pyproject.toml").read_text(encoding="utf8")
        self.assertIn(f'version = "{app.__version__}"', config)

    def test_file_equals_stdout_on_finding(self):
        self.assertEqual(self.invoke(*self.args, "--report", self.report, code=1), b"")
        data = self.report.read_bytes()
        self.assertTrue(data.endswith(b"\n"))
        self.assertNotIn(b"\r", data)
        self.assertEqual(json.loads(data), json.loads(self.invoke(*self.args, "--report", "-", code=1)))

    def test_no_overwrite(self):
        self.report.write_bytes(b"saved")
        self.invoke(*self.args, "--report", self.report, code=2)
        self.assertEqual(self.report.read_bytes(), b"saved")

    def test_reject_partial_options(self):
        self.invoke(*self.args, "--rep", self.report, code=2)
        self.assertFalse(self.report.exists())

    def test_missing_directory(self):
        self.invoke(*self.args, "--report", "missing/result.json", code=2)

    def inputs(self):
        self.srt = self.dir / "giriş.srt"
        self.text = "1\r\n00:00:00,000 --> 00:00:01,000\r\nİğde ışığı\r\n"
        self.srt.write_bytes(self.text.encode("utf-8-sig"))
        (self.dir / "kesim.json").write_bytes(b"[[0,800]]")
        self.args = [self.srt.name, "kesim.json", "--check"]

    def test_legacy_and_utf16_to_utf8(self):
        for codec in ("cp1254", "utf-16"):
            self.srt.write_bytes(self.text.encode(codec))
            path = self.dir / (codec + ".srt")
            self.invoke(*self.args, "--srt-encoding", codec, "--out", path, code=1)
            data = path.read_bytes()
            self.assertIn("İğde ışığı".encode("utf8"), data)
            self.assertNotIn(b"\r", data)
            self.assertFalse(data.startswith(b"\xef\xbb\xbf"))

    def test_decode_failure_no_outputs(self):
        self.srt.write_bytes(self.text.encode("cp1254"))
        self.invoke(*self.args, "--report", self.report, "--out", "new.srt", code=2)
        self.assertFalse(self.report.exists())
        self.assertFalse((self.dir / "new.srt").exists())

    def test_collision_and_rollback(self):
        self.invoke(*self.args, "--report", self.report, "--out", self.report, code=2)
        self.assertFalse(self.report.exists())
        before = self.srt.read_bytes()
        self.invoke(*self.args, "--report", self.report, "--out", self.srt, code=2)
        self.assertEqual(self.srt.read_bytes(), before)
        self.assertFalse(self.report.exists())

    def test_cr_only_library_input(self):
        text = self.text.replace("\r\n", "\r")
        self.assertEqual(len(app.parse(text + "\r" + text)), 2)
