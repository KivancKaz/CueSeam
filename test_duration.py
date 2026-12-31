import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
import cueseam as cs


class SourceDuration(unittest.TestCase):
    def test_nearest_endpoint_outside_media(self):
        cues = [cs.Cue(600, 1100, "line")]
        spans = [(0, 950)]
        self.assertEqual(cs.joint_plan(cues, spans)[1]["keep_ms"], [[0, 1100]])
        self.assertEqual(cs.joint_plan(cues, spans, source_duration=1000)[1]["keep_ms"], [[0, 600]])

    def test_no_feasible_move(self):
        cues = [cs.Cue(600, 1100, "line")]
        report, _ = cs.audit(cues, [(0, 950)], max_shift=200, source_duration=1000)
        self.assertEqual(report["plan"]["unresolved"], 1)
        self.assertEqual(report["plan"]["keep_ms"], [[0, 950]])

    def test_in_bounds_boundary_and_invalids(self):
        for duration in (0, -1, True, 3.5, 9):
            with self.assertRaises(ValueError):
                cs.joint_plan([], [(0, 10)], source_duration=duration)
        self.assertEqual(cs.joint_plan([], [(0, 10)], source_duration=10)[1]["keep_ms"], [[0, 10]])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            srt, keep = p / "s.srt", p / "keep.json"
            srt.write_text("1\n00:00:00,600 --> 00:00:01,100\nline", encoding="utf8")
            keep.write_text("[[0,950]]", encoding="utf8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cs.main([str(srt), str(keep), "--source-duration", "1000"]), 0)
            self.assertEqual(json.loads(out.getvalue())["plan"]["keep_ms"], [[0, 600]])
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cs.main([str(srt), str(keep), "--source-duration", "949", "--out", str(p/"out.srt")]), 2)
            self.assertFalse((p/"out.srt").exists())
