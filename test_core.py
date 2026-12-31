import unittest
import cueseam as cs


class Cuts(unittest.TestCase):
    def test_edges(self):
        cues = cs.parse("1\n00:00:01,000 --> 00:00:03,000\nHello")
        self.assertEqual(cs.project(cues, [(0, 1000), (2000, 3500)]),
                         [(1, cs.Cue(1000, 2000, "Hello"))])

    def test_split(self):
        self.assertEqual(len(cs.project([cs.Cue(0, 9, "a")], [(0, 3), (5, 8)])), 2)

    def test_order(self):
        with self.assertRaises(ValueError):
            cs.intervals([(1, 4), (3, 5)])


class Review(unittest.TestCase):
    def test_adjacent(self):
        self.assertEqual(cs.intervals([(0, 1), (1, 2)]), [(0, 2)])

    def test_roundtrip(self):
        c = cs.Cue(100, 360000001, "Çığ\nline")
        self.assertEqual(cs.parse("\ufeff" + cs.render([(1, c)]).replace("\n", "\r\n")), [c])

    def test_nested(self):
        r, _ = cs.audit([cs.Cue(1, 6, "x"), cs.Cue(4, 8, "y")], [(5, 9)])
        self.assertEqual(r["edges"][0]["suggested_ms"], 8)

    def test_impossible(self):
        r, _ = cs.audit([cs.Cue(0, 90, "x")], [(1, 3), (5, 6), (7, 9)])
        self.assertIsNone(r["edges"][2]["suggested_ms"])
        self.assertEqual(r["events"][0]["lost_ms"], 85)

    def test_invalid(self):
        for value in ("", "1\ninvalid", "00:60:00,000 --> 00:61:00,000\nx"):
            with self.assertRaises(ValueError):
                cs.parse(value)

    def test_exact(self):
        r, _ = cs.audit([cs.Cue(1, 5, "a"), cs.Cue(5, 8, "b")], [(5, 8)], 1)
        self.assertEqual(r["edges"], [])
        self.assertEqual(r["events"][0]["flags"], ["removed"])


class RandomCuts(unittest.TestCase):
    def test_oracle(self):
        import random
        rng = random.Random(267)
        for _ in range(400):
            points = sorted(rng.sample(range(30), 8))
            spans = list(zip(points[::2], points[1::2]))
            timeline = [t for a, b in spans for t in range(a, b)]
            a, b = sorted(rng.sample(range(30), 2))
            review, parts = cs.audit([cs.Cue(a, b, "a")], spans)
            actual = [t for _, part in parts for t in range(part.start, part.end)]
            self.assertEqual(actual, [i for i, t in enumerate(timeline) if a <= t < b])
            for edge in review["edges"]:
                x = edge["suggested_ms"]
                self.assertFalse(x is not None and a < x < b)

    def test_bad_range(self):
        for span in ([], [[False, 10]], [[0, 1.1]], [[0, 0]], [[-1, 2]]):
            with self.assertRaises(ValueError):
                cs.intervals(span)
