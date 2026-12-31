import random
import unittest
from cueseam import Cue, insert_slots


class Clearance(unittest.TestCase):
    def test_cut_inside_blank(self):
        self.assertEqual(insert_slots([], 1000, 600, cuts=[500])["choices"], 0)

    def test_legal_starts(self):
        rng = random.Random(751)
        for _ in range(500):
            cuts = rng.sample(range(1, 80), rng.randrange(9))
            length, pad = rng.randint(1, 20), rng.randint(0, 6)
            parts = [(i, Cue(t, t+4, "x")) for i,t in enumerate(sorted(rng.sample(range(77), 4)))]
            actual = insert_slots(parts, 80, length, padding=pad, cuts=cuts)
            expected = []
            for i in range(pad, 81-length-pad):
                a,b = i-pad,i+length+pad
                if any(a<c<b for c in cuts) or any(a<x.end and x.start<b for _,x in parts):
                    continue
                expected.append(i)
            self.assertEqual([i for a,b in actual["starts_ms"] for i in range(a,b+1)], expected)
