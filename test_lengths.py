"""Duration constraints on source edit proposals."""
import contextlib
import io
import itertools
import json
from pathlib import Path
import random
import unittest

import cueseam as cs


class ProtectedLengths(unittest.TestCase):
    def test_gap_collapse(self):
        cues = [cs.Cue(100, 999, "x")]
        spans = [(0, 900), (1000, 2000)]
        self.assertEqual(cs.joint_plan(cues, spans, 100)[1]["keep_ms"][0][1], 999)
        edges, plan = cs.joint_plan(cues, spans, 100, min_gap=50)
        self.assertEqual(plan["keep_ms"], [[0, 900], [1000, 2000]])
        self.assertIsNone(edges[0]["suggested_ms"])

    def test_short_existing_keep(self):
        cues = [cs.Cue(10, 100, "x")]
        for floor, end in [(10, 10), (11, 20), (1000, 20)]:
            _, plan = cs.joint_plan(cues, [(0, 5), (5, 20)], 10, min_keep=floor)
            self.assertEqual(plan["keep_ms"], [[0, end]])

    def test_one_shot_input(self):
        cues = [cs.Cue(0, 9, "x"), cs.Cue(2, 8, "y")]
        spans = [(1, 3), (6, 10)]
        self.assertEqual(cs.audit(iter(cues), iter(spans)), cs.audit(cues, spans))

    def test_invalid_lengths(self):
        for key in ("min_keep", "min_gap"):
            for x in (0, -1, False, 1.5, None):
                with self.assertRaises(ValueError):
                    cs.joint_plan([], [(0, 5)], **{key: x})

    def test_cli(self):
        folder = Path(__file__).parent / "examples"
        args = [str(folder / "interview.srt"), str(folder / "keep.json")]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cs.main(args + ["--min-keep", "1800", "--min-gap", "1900"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["plan"]["unresolved"], 1)
        self.assertEqual(report["plan"]["keep_ms"], [[0, 1800], [4000, 6000]])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cs.main(args + ["--min-gap", "0"]), 2)

    def test_random_reference(self):
        # Enumerate integer positions up to the first safe point in each
        # direction. No production band merging or DP used in this oracle.
        rng = random.Random(9191)
        for _ in range(1000):
            points = sorted(rng.sample(range(20), 6))
            spans = list(zip(points[::2], points[1::2]))
            cues = [cs.Cue(*sorted(rng.sample(range(23), 2)), "x")
                    for _ in range(rng.randint(1, 5))]
            unsafe = {t for c in cues for t in range(c.start+1, c.end)}
            limit = rng.choice([0, 2, 6, 25])
            keep, gap = rng.randint(1, 8), rng.randint(1, 8)
            options = []
            for t in points:
                choices = {t}
                for step in (-1, 1):
                    v = t
                    while v in unsafe:
                        v += step
                    if abs(v-t) <= limit:
                        choices.add(v)
                options.append(choices)
            floors = [min(b-a, threshold) for a, b, threshold in
                      zip(points, points[1:], [keep, gap, keep, gap, keep])]
            expected = min(
                (sum(x in unsafe for x in trial),
                 sum(abs(a-b) for a, b in zip(points, trial)), trial[::-1])
                for trial in itertools.product(*options)
                if all(b-a >= f for a, b, f in zip(trial, trial[1:], floors)))
            _, plan = cs.joint_plan(cues, spans, limit, min_keep=keep, min_gap=gap)
            actual = tuple(itertools.chain.from_iterable(plan["keep_ms"]))
            self.assertEqual((plan["unresolved"], plan["total_shift_ms"],
                              actual[::-1]), expected)

    def test_dense_band(self):
        n = 10000
        cues = [cs.Cue(i*4, i*4+6, "x") for i in range(n)]
        spans = [(4*i+1, 4*i+3) for i in range(n)]
        edges, plan = cs.joint_plan(cues, spans, min_keep=2, min_gap=2)
        self.assertEqual(len(edges), 2*n)
        self.assertEqual(plan["unresolved"], 2*n-2)
        self.assertEqual(plan["total_shift_ms"], 4)
        self.assertEqual(plan["keep_ms"][0], [0, 3])
        self.assertEqual(plan["keep_ms"][-1], [4*n-3, 4*n+2])
