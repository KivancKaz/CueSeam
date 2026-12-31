import json
from pathlib import Path
import unittest

import cueseam as cs


class Lesson(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).parent / "examples"
        self.cues = cs.parse((base / "lesson.srt").read_text(encoding="utf8"))
        self.spans = json.loads((base / "lesson.json").read_text(encoding="utf8"))

    def test_review_then_recheck(self):
        review, _ = cs.audit(self.cues, self.spans, max_shift=150)
        self.assertEqual(review["events"][0]["lost_ms"], 100)
        self.assertEqual(review["plan"]["keep_ms"], [[0, 1000], [1800, 3000], [3900, 4900]])
        self.assertEqual(review["duration_ms"], 3100)
        fixed, _ = cs.audit(self.cues, review["plan"]["keep_ms"])
        self.assertEqual((fixed["events"], fixed["edges"]), ([], []))
        self.assertEqual(fixed["duration_ms"], 3200)

    def test_preserve_pause(self):
        edges, plan = cs.joint_plan(self.cues, self.spans, max_shift=150, min_gap=850)
        self.assertEqual(plan["unresolved"], 1)
        self.assertIsNone(edges[0]["suggested_ms"])
        self.assertEqual(plan["keep_ms"], self.spans)

    def test_sparse_backtracking(self):
        spans = [(20*i, 20*i+10) for i in range(2000)]
        cues = [cs.Cue(i*20+7, i*20+11, "x") for i in (0, 101, 1999)]
        edges, plan = cs.joint_plan(reversed(cues), spans, max_shift=2)
        self.assertEqual([e["suggested_ms"] for e in edges], [11, 2031, 39991])
        self.assertEqual(plan["total_shift_ms"], 3)
        self.assertEqual(plan["duration_delta_ms"], 3)
        self.assertEqual(plan["keep_ms"][1:101], [list(s) for s in spans[1:101]])
