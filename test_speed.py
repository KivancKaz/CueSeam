import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import cueseam as c


class Speed(unittest.TestCase):
    def test_threshold(self):
        cue = c.Cue(0, 1000, "a\nb")
        self.assertEqual(c.fast_fragments([cue], [(1, cue)], 2), [])
        self.assertFalse(c.fast_fragments([cue], [(1, cue)], 1)[0]["source_passed"])

    def test_split(self):
        d = Path(__file__).parent/"examples"
        with redirect_stdout(io.StringIO()) as out:
            status = c.main([str(d/"interview.srt"), str(d/"keep.json"), "--max-cps", "20"])
        self.assertEqual(status, 1)
        self.assertEqual(json.loads(out.getvalue())["fast_fragments"],
                         [dict(cue=2, output=i, characters=29, duration_ms=t, source_passed=True)
                          for i, t in [(2, 800), (3, 300)]])
