import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import cueseam as app


class Insights(unittest.TestCase):
    def cli(self, *args):
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(app.main(list(args)), 0)
        return json.loads(buf.getvalue())

    def test_nested(self):
        parts = [(1, app.Cue(10, 90, "a")), (2, app.Cue(20, 30, "b"))]
        self.assertEqual(app.coverage(parts, 100),
                         dict(covered_ms=80, blank_ms=20, gap_count=2, longest_gap_ms=10))

    def test_coverage_cli(self):
        d = Path(__file__).parent/"examples"
        row = self.cli(str(d/"interview.srt"), str(d/"keep.json"), "--coverage")
        self.assertEqual(row["coverage"]["blank_ms"], 1000)

    def test_gap_tie(self):
        self.assertEqual(app.top_gaps([(1, app.Cue(10, 20, "a"))], 30, 1),
                         [dict(start_ms=0, end_ms=10, duration_ms=10)])

    def test_gap_cli(self):
        d = Path(__file__).parent/"examples"
        row = self.cli(str(d/"interview.srt"), str(d/"keep.json"), "--top-gaps", "2")
        self.assertEqual([x["start_ms"] for x in row["top_gaps"]], [2100, 3600])

    def test_seam_cli(self):
        d = Path(__file__).parent/"examples"
        row = self.cli(str(d/"interview.srt"), str(d/"keep.json"), "--seams")
        self.assertEqual(row["seams"], [dict(output_ms=1800, cut_ms=[1800, 3700],
                                             left=[2], right=[2], continuing=[2])])

    def test_adjacent_and_empty(self):
        keep = [[10, 20], [20, 30], [50, 60], [90, 100]]
        self.assertEqual([r["output_ms"] for r in app.seams([], keep)], [20, 30])

    def test_literal_vtt(self):
        cue = app.Cue(1, 1234, "<i>A & B</i> -->\nİ")
        self.assertEqual(app.render_vtt([(1, cue)]),
                         "WEBVTT\n\n00:00:00.001 --> 00:00:01.234\n"
                         "&lt;i&gt;A &amp; B&lt;/i&gt; --&gt;\nİ\n")
        self.assertEqual(app.render_vtt([]), "WEBVTT\n\n")

    def test_vtt_export(self):
        d = Path(__file__).parent/"examples"
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"film.vtt"
            args = [str(d/"interview.srt"), str(d/"keep.json"), "--vtt", str(path)]
            report = self.cli(*args)
            content = path.read_bytes()
            self.assertEqual(content.count(b" --> "), report["output_cues"])
            self.assertIn(b"00:00:01.800 --> 00:00:02.100", content)
            from contextlib import redirect_stderr
            with redirect_stderr(io.StringIO()):
                self.assertEqual(app.main(args), 2)
            self.assertEqual(path.read_bytes(), content)

    def test_map_split(self):
        d = Path(__file__).parent/"examples"
        row = self.cli(str(d/"interview.srt"), str(d/"keep.json"), "--source-map")
        self.assertEqual(row["source_map"][2], dict(output=3, cue=2, segment=2,
                                                    output_ms=[1800, 2100], source_ms=[3700, 4000]))

    def test_map_empty_keep_and_adjacent(self):
        keep = [[10, 20], [30, 40], [40, 50], [70, 90]]
        cues = [app.Cue(39, 75, "a"), app.Cue(33, 45, "b")]
        rows = app.source_map(app.project(cues, keep), keep)
        self.assertEqual([(r["cue"], r["segment"], r["source_ms"]) for r in rows],
                         [(2, 2, [33, 45]), (1, 2, [39, 50]), (1, 3, [70, 75])])
        self.assertEqual(app.source_map([], keep), [])

    def test_durations(self):
        d = Path(__file__).parent/"examples"
        row = self.cli(str(d/"interview.srt"), str(d/"keep.json"), "--durations")
        self.assertEqual(row["durations"], dict(min_ms=300, median_ms=900, max_ms=1000))
        self.assertIsNone(app.durations([])["median_ms"])

    def test_ranked_speed(self):
        d = Path(__file__).parent/"examples"
        row = self.cli(str(d/"interview.srt"), str(d/"keep.json"), "--top-cps", "1")
        self.assertEqual(row["top_cps"], [dict(output=3, cue=2, cps=96.667)])

    def test_simultaneous(self):
        parts = [(i, app.Cue(a, b, "x")) for i, (a,b) in
                 enumerate([(0, 10), (5, 15), (6, 7), (15, 18)])]
        self.assertEqual(app.concurrency(parts), dict(peak=3, overlap_ms=5))

    def test_compact_failure(self):
        d = Path(__file__).parent / "examples"
        args = [str(d/"interview.srt"), str(d/"keep.json"), "--check"]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.main(args + ["--compact"]), 1)
        row = json.loads(out.getvalue())
        self.assertEqual(len(out.getvalue().splitlines()), 1)
        with redirect_stdout(io.StringIO()) as original:
            self.assertEqual(app.main(args), 1)
        self.assertEqual(row, json.loads(original.getvalue()))

    def test_summary_failure(self):
        d = Path(__file__).parent / "examples"
        args = [str(d/"interview.srt"), str(d/"keep.json"), "--check"]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.main(args + ["--summary", "--compact"]), 1)
        row = json.loads(out.getvalue())
        self.assertEqual(row["exit_code"], 1)
        self.assertIn("flags", row)
        self.assertNotIn("events", row)

    def test_envelope_failure(self):
        d = Path(__file__).parent / "examples"
        args = [str(d/"interview.srt"), str(d/"keep.json"), "--check"]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.main(args + ["--envelope", "--compact"]), 1)
        row = json.loads(out.getvalue())
        self.assertEqual((row["tool"], row["version"], row["exit_code"]),
                         ("cueseam", app.__version__, 1))
        self.assertEqual(row["mode"], "detail")
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(app.main(args + ["--envelope", "--summary"]), 1)
        self.assertEqual(json.loads(buf.getvalue())["data"]["exit_code"], 1)
