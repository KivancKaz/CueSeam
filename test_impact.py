import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import cueseam as cs


class Impact(unittest.TestCase):
    def review(self, *flags):
        d = Path(__file__).parent / "examples"
        with redirect_stdout(io.StringIO()) as out:
            status = cs.main([str(d/"interview.srt"), str(d/"keep.json"), *flags])
        return status, json.loads(out.getvalue())

    def test_split_loss(self):
        status, report = self.review("--check-plan-loss")
        self.assertEqual(status, 1)
        self.assertEqual(report.pop("plan_impact"), [dict(cue=2, before_ms=1100, after_ms=0)])
        self.assertEqual(self.review(), (0, report))

    def test_fixed(self):
        status, report = self.review("--check-plan-loss", "--max-shift", "0")
        self.assertEqual((status, report["plan_impact"]), (0, []))

    def test_offsetting_changes(self):
        cues = [cs.Cue(0, 100, "a"), cs.Cue(100, 200, "b")]
        parts = cs.project(cues, [[0, 100]])
        self.assertEqual(cs.plan_impact(cues, parts, [[50, 150]]),
                         [dict(cue=1, before_ms=100, after_ms=50),
                          dict(cue=2, before_ms=0, after_ms=50)])
