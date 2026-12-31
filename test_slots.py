import random
import unittest
import cueseam as app


class Slots(unittest.TestCase):
    def scenario(self, seed):
        rng = random.Random(seed)
        duration = rng.randrange(10, 151)
        length = rng.randrange(1, 40)
        parts = []
        occupied = set()
        for i in range(rng.randrange(12)):
            a = rng.randrange(duration)
            b = rng.randint(a+1, duration)
            parts.append((i, app.Cue(a, b, "sample")))
            occupied.update(range(a, b))
        parts.sort(key=lambda p: p[1].start)
        expected = [a for a in range(duration-length+1)
                    if occupied.isdisjoint(range(a, a+length))]
        result = app.insert_slots(parts, duration, length)
        self.assertEqual(result["choices"], len(expected))
        self.assertEqual([i for a,b in result["starts_ms"] for i in range(a,b+1)], expected)


for seed in range(1, 651):
    setattr(Slots, f"test_slot_{seed:03}", lambda self, n=seed: self.scenario(n))
