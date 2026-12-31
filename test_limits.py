import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

import cueseam as app


class Limits(unittest.TestCase):
    def check_limit(self, option, field, bad, good):
        with TemporaryDirectory() as d:
            p = Path(d) / "input.srt"
            p.write_text("00:00:00,000 --> 00:00:01,000\nabcd\nx\n\n"
                         "00:00:00,500 --> 00:00:03,500\ny\n\n"
                         "00:00:01,700 --> 00:00:01,900\nz\n", encoding="utf8")
            k = Path(d) / "keep.json"
            k.write_text("[[0,1000],[3000,4000]]", encoding="utf8")
            argv = [str(p), str(k)]
            for flags in ([],):
                for limit, expected in [(bad, 1), (good, 0)]:
                    with redirect_stdout(io.StringIO()) as buf:
                        status = app.main(argv + flags + [option, str(limit)])
                    self.assertEqual(status, expected)
                    data = json.loads(buf.getvalue())
                    rows = data if isinstance(data, list) else [data]
                    self.assertEqual(any(field in row.get("violations", {}) for row in rows),
                                     bool(expected))
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                app.main(argv + [option, "-1"])
            self.assertEqual(error.exception.code, 2)

    def test_max_lines(self):
        self.check_limit("--max-lines", "lines", 1, 2)

    def test_max_columns(self):
        self.check_limit("--max-columns", "columns", 3, 4)

    def test_max_duration_ms(self):
        self.check_limit("--max-duration-ms", "duration_ms", 999, 1000)

    def test_max_overlap_ms(self):
        self.check_limit("--max-overlap-ms", "overlap_ms", 499, 500)

    def test_max_removed(self):
        self.check_limit("--max-removed", "removed", 0, 1)

    def test_max_output(self):
        self.check_limit("--max-output", "output", 2, 3)

    def test_max_fragments(self):
        self.check_limit("--max-fragments", "fragments", 1, 2)

    def test_max_lost_ms(self):
        self.check_limit("--max-lost-ms", "lost_ms", 1999, 2000)

    def test_max_shift_total(self):
        self.check_limit("--max-shift-total", "shift_total", 0, 10000)

    def test_max_drift_ms(self):
        self.check_limit("--max-drift-ms", "drift_ms", 0, 10000)

    def test_joint_plan_limits(self):
        d = Path(__file__).parent / "examples"
        with redirect_stdout(io.StringIO()) as buf:
            code = app.main([str(d/"interview.srt"), str(d/"keep.json"),
                             "--max-drift-ms", "1099", "--max-shift-total", "0"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(buf.getvalue())["violations"],
                         {"drift_ms": 1100, "shift_total": 1100})
