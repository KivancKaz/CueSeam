"""Cross-check the joint plan with brute force, independent of its DP."""
import contextlib
import io
import itertools
import json
from pathlib import Path
import random
import unittest

import cueseam as cs


def oracle(cues, spans, limit):
    points = list(itertools.chain.from_iterable(spans))
    options = []
    for t in points:
        # Expand the connected interior by repeatedly including overlapping cues.
        low = high = t
        while True:
            old = low, high
            for cue in cues:
                if cue.start < high and cue.end > low:
                    low, high = min(low, cue.start), max(high, cue.end)
            if old == (low, high):
                break
        options.append({v for v in (low, t, high)
                        if limit is None or abs(v-t) <= limit})

    def cost(trial):
        remaining = sum(any(c.start < v < c.end for c in cues) for v in trial)
        return remaining, sum(abs(v-t) for v, t in zip(trial, points)), trial[::-1]

    return min(cost(trial) for trial in itertools.product(*options)
               if all(a < b for a, b in zip(trial, trial[1:])))


class JointCuts(unittest.TestCase):
    touching = [cs.Cue(0, 10, "a"), cs.Cue(10, 20, "b")]
    spans = [(0, 9), (11, 20)]

    def test_preserve_gap(self):
        edges, plan = cs.joint_plan(self.touching, self.spans)
        self.assertEqual(plan["unresolved"], 1)
        self.assertEqual(plan["keep_ms"], [[0, 9], [10, 20]])
        self.assertEqual([e["suggested_ms"] for e in edges], [None, 10])

    def test_second_best_prevents_collision(self):
        edges, plan = cs.joint_plan(self.touching, [(9, 11)])
        self.assertEqual(plan["keep_ms"], [[0, 10]])
        self.assertEqual(plan["unresolved"], 0)
        self.assertEqual(plan["duration_delta_ms"], 8)
        self.assertEqual(len(edges), 2)

    def test_limit(self):
        for limit, unresolved in [(0, 2), (1, 1), (8, 1), (9, 0)]:
            _, plan = cs.joint_plan(self.touching, [(9, 11)], limit)
            self.assertEqual(plan["unresolved"], unresolved)

    def test_meeting_is_safe(self):
        edges, plan = cs.joint_plan(self.touching, [(10, 13), (13, 20)])
        self.assertEqual(edges, [])
        self.assertEqual(plan["keep_ms"], [[10, 20]])

    def test_cli_no_apply(self):
        folder = Path(__file__).parent / "examples"
        args = [str(folder / "interview.srt"), str(folder / "keep.json"), "--max-shift"]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cs.main(args + ["300"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["plan"]["unresolved"], 1)
        self.assertEqual(report["plan"]["duration_delta_ms"], -300)
        self.assertEqual(report["duration_ms"], 4100)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cs.main(args + ["-1"]), 2)

    def test_exhaustive_combinations(self):
        rng = random.Random(20261231)
        for _ in range(600):
            points = sorted(rng.sample(range(19), 6))
            spans = list(zip(points[::2], points[1::2]))
            cues = [cs.Cue(*sorted(rng.sample(range(22), 2)), str(i))
                    for i in range(rng.randrange(1, 6))]
            limit = rng.choice([0, 1, 4, 8, None])
            edges, plan = cs.joint_plan(cues, spans, limit)
            chosen = list(itertools.chain.from_iterable(plan["keep_ms"]))
            self.assertEqual((plan["unresolved"], plan["total_shift_ms"],
                              tuple(reversed(chosen))), oracle(cues, spans, limit))
            self.assertEqual(sum(e["suggested_ms"] is None for e in edges),
                             plan["unresolved"])
            for edge in edges:
                t = edge["suggested_ms"]
                if t is not None:
                    self.assertFalse(any(c.start < t < c.end for c in cues))

    def test_projection_reference(self):
        rng = random.Random(3)
        for _ in range(250):
            points = sorted(rng.sample(range(60), 12))
            spans = list(zip(points[::2], points[1::2]))
            cues = [cs.Cue(*sorted(rng.sample(range(60), 2)), str(i))
                    for i in range(15)]
            expected = []
            offset = 0
            for a, b in spans:
                for i, c in enumerate(cues, 1):
                    start, end = max(a, c.start), min(b, c.end)
                    if start < end:
                        expected.append((i, cs.Cue(offset+start-a, offset+end-a, c.text)))
                offset += b-a
            expected.sort(key=lambda pair: pair[1].start)
            self.assertEqual(cs.project(cues, spans), expected)

    def test_long_edit(self):
        count = 5000
        cues = [cs.Cue(10*i, 10*i+6, "x") for i in range(count)]
        spans = [(10*i+1, 10*i+8) for i in range(count)]
        report, parts = cs.audit(cues, spans, max_shift=1)
        self.assertEqual(len(parts), count)
        self.assertEqual(report["plan"]["total_shift_ms"], count)
        self.assertEqual(report["plan"]["unresolved"], 0)
