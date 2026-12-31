import unittest
import cueseam as cs


class Dialogue(unittest.TestCase):
    def test_arrow_text_round_trip(self):
        cue = cs.Cue(0, 1000, "İzmir --> Manisa\nA --> B --> C")
        self.assertEqual(cs.parse(cs.render([(1, cue)])), [cue])

    def test_missing_separator(self):
        for line in ("00:00:01,000 --> 00:00:02,000", "  00:00:01.000 --> bad"):
            with self.assertRaises(ValueError):
                cs.parse("00:00:00,000 --> 00:00:01,000\nA\n2\n" + line + "\nB")

    def test_arrow_is_not_timing(self):
        with self.assertRaises(ValueError):
            cs.parse("1\nA --> B\nC")
