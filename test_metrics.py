import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import cueseam as app


class Metrics(unittest.TestCase):
    def arguments(self):
        d = Path(__file__).parent / "examples"
        return [str(d/"interview.srt"), str(d/"keep.json")]

    def check(self, key, expected, flags):
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(app.main(self.arguments() + ["--metric", key] + flags), 0)
        row = json.loads(buf.getvalue())
        self.assertAlmostEqual(row["metrics"][key], expected)

    def test_mean_characters(self):
        self.check("mean_characters", 21.25, ['--summary'])

    def test_mean_words(self):
        self.check("mean_words", 3.75, [])

    def test_mean_gap_ms(self):
        self.check("mean_gap_ms", 500, ['--summary'])

    def test_mean_keep_ms(self):
        self.check("mean_keep_ms", 2050, [])

    def test_mean_cut_ms(self):
        self.check("mean_cut_ms", 1900, ['--summary'])

    def test_mean_lost_ms(self):
        self.check("mean_lost_ms", 633.3333333333334, [])

    def test_mean_fragments(self):
        self.check("mean_fragments", 1.3333333333333333, ['--summary'])

    def test_mean_start_gap_ms(self):
        self.check("mean_start_gap_ms", 866.6666666666666, [])

    def test_mean_visible_ms(self):
        self.check("mean_visible_ms", 1033.3333333333333, ['--summary'])

    def test_mean_line_chars(self):
        self.check("mean_line_chars", 21.25, [])

    def test_median_characters(self):
        self.check("median_characters", 22.0, ['--summary'])

    def test_median_words(self):
        self.check("median_words", 4.0, [])

    def test_median_gap_ms(self):
        self.check("median_gap_ms", 500.0, ['--summary'])

    def test_median_keep_ms(self):
        self.check("median_keep_ms", 2050.0, [])

    def test_median_cut_ms(self):
        self.check("median_cut_ms", 1900, ['--summary'])

    def test_median_lost_ms(self):
        self.check("median_lost_ms", 0, [])

    def test_median_fragments(self):
        self.check("median_fragments", 1, ['--summary'])

    def test_median_start_gap_ms(self):
        self.check("median_start_gap_ms", 800, [])

    def test_median_visible_ms(self):
        self.check("median_visible_ms", 1000, ['--summary'])

    def test_median_line_chars(self):
        self.check("median_line_chars", 22.0, [])

    def test_p90_characters(self):
        self.check("p90_characters", 29, ['--summary'])

    def test_p90_words(self):
        self.check("p90_words", 5, [])

    def test_p90_gap_ms(self):
        self.check("p90_gap_ms", 500, ['--summary'])

    def test_p90_keep_ms(self):
        self.check("p90_keep_ms", 2300, [])

    def test_p90_cut_ms(self):
        self.check("p90_cut_ms", 1900, ['--summary'])

    def test_p90_lost_ms(self):
        self.check("p90_lost_ms", 1900, [])

    def test_p90_fragments(self):
        self.check("p90_fragments", 2, ['--summary'])

    def test_p90_start_gap_ms(self):
        self.check("p90_start_gap_ms", 1000, [])

    def test_p90_visible_ms(self):
        self.check("p90_visible_ms", 1100, ['--summary'])

    def test_p90_line_chars(self):
        self.check("p90_line_chars", 29, [])

    def test_range_characters(self):
        self.check("range_characters", 17, ['--summary'])

    def test_range_words(self):
        self.check("range_words", 3, [])

    def test_range_gap_ms(self):
        self.check("range_gap_ms", 0, ['--summary'])

    def test_range_keep_ms(self):
        self.check("range_keep_ms", 500, [])

    def test_range_cut_ms(self):
        self.check("range_cut_ms", 0, ['--summary'])

    def test_range_lost_ms(self):
        self.check("range_lost_ms", 1900, [])

    def test_range_fragments(self):
        self.check("range_fragments", 1, ['--summary'])

    def test_range_start_gap_ms(self):
        self.check("range_start_gap_ms", 200, [])

    def test_range_visible_ms(self):
        self.check("range_visible_ms", 100, ['--summary'])

    def test_range_line_chars(self):
        self.check("range_line_chars", 17, [])

    def test_metric_count_characters(self):
        self.check("count_characters", 4, ["--summary"])

    def test_metric_count_words(self):
        self.check("count_words", 4, ["--summary"])

    def test_metric_count_gap_ms(self):
        self.check("count_gap_ms", 2, ["--summary"])

    def test_metric_count_keep_ms(self):
        self.check("count_keep_ms", 2, ["--summary"])

    def test_metric_count_cut_ms(self):
        self.check("count_cut_ms", 1, ["--summary"])

    def test_metric_count_lost_ms(self):
        self.check("count_lost_ms", 3, ["--summary"])

    def test_metric_count_fragments(self):
        self.check("count_fragments", 3, ["--summary"])

    def test_metric_count_start_gap_ms(self):
        self.check("count_start_gap_ms", 3, ["--summary"])

    def test_metric_count_visible_ms(self):
        self.check("count_visible_ms", 3, ["--summary"])

    def test_metric_count_line_chars(self):
        self.check("count_line_chars", 4, ["--summary"])

    def test_metric_stdev_characters(self):
        self.check("stdev_characters", 7.8222439235810075, ["--summary"])

    def test_metric_stdev_words(self):
        self.check("stdev_words", 1.299038105676658, ["--summary"])

    def test_metric_stdev_gap_ms(self):
        self.check("stdev_gap_ms", 0.0, ["--summary"])

    def test_metric_stdev_keep_ms(self):
        self.check("stdev_keep_ms", 250.0, ["--summary"])

    def test_metric_stdev_cut_ms(self):
        self.check("stdev_cut_ms", 0.0, ["--summary"])

    def test_metric_stdev_lost_ms(self):
        self.check("stdev_lost_ms", 895.6685895029601, ["--summary"])

    def test_metric_stdev_fragments(self):
        self.check("stdev_fragments", 0.4714045207910317, ["--summary"])

    def test_metric_stdev_start_gap_ms(self):
        self.check("stdev_start_gap_ms", 94.28090415820634, ["--summary"])

    def test_metric_stdev_visible_ms(self):
        self.check("stdev_visible_ms", 47.14045207910317, ["--summary"])

    def test_metric_stdev_line_chars(self):
        self.check("stdev_line_chars", 7.8222439235810075, ["--summary"])

    def test_metric_mad_characters(self):
        self.check("mad_characters", 7.0, ["--summary"])

    def test_metric_mad_words(self):
        self.check("mad_words", 1.0, ["--summary"])

    def test_metric_mad_gap_ms(self):
        self.check("mad_gap_ms", 0.0, ["--summary"])

    def test_metric_mad_keep_ms(self):
        self.check("mad_keep_ms", 250.0, ["--summary"])

    def test_metric_mad_cut_ms(self):
        self.check("mad_cut_ms", 0, ["--summary"])

    def test_metric_mad_lost_ms(self):
        self.check("mad_lost_ms", 0, ["--summary"])

    def test_metric_mad_fragments(self):
        self.check("mad_fragments", 0, ["--summary"])

    def test_metric_mad_start_gap_ms(self):
        self.check("mad_start_gap_ms", 0, ["--summary"])

    def test_metric_mad_visible_ms(self):
        self.check("mad_visible_ms", 0, ["--summary"])

    def test_metric_mad_line_chars(self):
        self.check("mad_line_chars", 7.0, ["--summary"])

    def verify_bound(self, kind, key, expected):
        from decimal import Decimal
        boundary = Decimal(str(expected))
        if kind == "drift":
            boundary = Decimal("1")
        for delta in (0, 1):
            limit = boundary + (delta if kind == "floor" else -delta)
            if limit < 0:
                self.assertEqual(app.evaluate_limits({(kind, key): boundary},
                                                     {key: None}, {})[0]["status"], "unavailable")
                continue
            args = self.arguments() + ["--" + kind, f"{key}={limit}", "--envelope", "--summary"]
            if kind == "drift":
                tmp = TemporaryDirectory()
                self.addCleanup(tmp.cleanup)
                path = Path(tmp.name)/"base.json"
                path.write_text(json.dumps(dict(schema=1, tool=app.__name__, data=dict(
                    metrics={key: expected + 1}))), encoding="utf8")
                args += ["--baseline", str(path)]
            with redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(app.main(args), delta)
            row = json.loads(buf.getvalue())
            self.assertEqual(row["exit_code"], delta)
            result = row["data"]["limits"][0]
            self.assertEqual(result["status"], "fail" if delta else "pass")
            self.assertAlmostEqual(result["actual"], expected)

    def test_ceiling_mean_characters(self):
        self.verify_bound("ceiling", "mean_characters", 21.25)

    def test_ceiling_mean_words(self):
        self.verify_bound("ceiling", "mean_words", 3.75)

    def test_ceiling_mean_gap_ms(self):
        self.verify_bound("ceiling", "mean_gap_ms", 500.0)

    def test_ceiling_mean_keep_ms(self):
        self.verify_bound("ceiling", "mean_keep_ms", 2050.0)

    def test_ceiling_mean_cut_ms(self):
        self.verify_bound("ceiling", "mean_cut_ms", 1900.0)

    def test_ceiling_mean_lost_ms(self):
        self.verify_bound("ceiling", "mean_lost_ms", 633.3333333333334)

    def test_ceiling_mean_fragments(self):
        self.verify_bound("ceiling", "mean_fragments", 1.3333333333333333)

    def test_ceiling_mean_start_gap_ms(self):
        self.verify_bound("ceiling", "mean_start_gap_ms", 866.6666666666666)

    def test_ceiling_mean_visible_ms(self):
        self.verify_bound("ceiling", "mean_visible_ms", 1033.3333333333333)

    def test_ceiling_mean_line_chars(self):
        self.verify_bound("ceiling", "mean_line_chars", 21.25)

    def test_ceiling_median_characters(self):
        self.verify_bound("ceiling", "median_characters", 22.0)

    def test_ceiling_median_words(self):
        self.verify_bound("ceiling", "median_words", 4.0)

    def test_ceiling_median_gap_ms(self):
        self.verify_bound("ceiling", "median_gap_ms", 500.0)

    def test_ceiling_median_keep_ms(self):
        self.verify_bound("ceiling", "median_keep_ms", 2050.0)

    def test_ceiling_median_cut_ms(self):
        self.verify_bound("ceiling", "median_cut_ms", 1900)

    def test_ceiling_median_lost_ms(self):
        self.verify_bound("ceiling", "median_lost_ms", 0)

    def test_ceiling_median_fragments(self):
        self.verify_bound("ceiling", "median_fragments", 1)

    def test_ceiling_median_start_gap_ms(self):
        self.verify_bound("ceiling", "median_start_gap_ms", 800)

    def test_ceiling_median_visible_ms(self):
        self.verify_bound("ceiling", "median_visible_ms", 1000)

    def test_ceiling_median_line_chars(self):
        self.verify_bound("ceiling", "median_line_chars", 22.0)

    def test_ceiling_p90_characters(self):
        self.verify_bound("ceiling", "p90_characters", 29)

    def test_ceiling_p90_words(self):
        self.verify_bound("ceiling", "p90_words", 5)

    def test_ceiling_p90_gap_ms(self):
        self.verify_bound("ceiling", "p90_gap_ms", 500)

    def test_ceiling_p90_keep_ms(self):
        self.verify_bound("ceiling", "p90_keep_ms", 2300)

    def test_ceiling_p90_cut_ms(self):
        self.verify_bound("ceiling", "p90_cut_ms", 1900)

    def test_ceiling_p90_lost_ms(self):
        self.verify_bound("ceiling", "p90_lost_ms", 1900)

    def test_ceiling_p90_fragments(self):
        self.verify_bound("ceiling", "p90_fragments", 2)

    def test_ceiling_p90_start_gap_ms(self):
        self.verify_bound("ceiling", "p90_start_gap_ms", 1000)

    def test_ceiling_p90_visible_ms(self):
        self.verify_bound("ceiling", "p90_visible_ms", 1100)

    def test_ceiling_p90_line_chars(self):
        self.verify_bound("ceiling", "p90_line_chars", 29)

    def test_ceiling_range_characters(self):
        self.verify_bound("ceiling", "range_characters", 17)

    def test_ceiling_range_words(self):
        self.verify_bound("ceiling", "range_words", 3)

    def test_ceiling_range_gap_ms(self):
        self.verify_bound("ceiling", "range_gap_ms", 0)

    def test_ceiling_range_keep_ms(self):
        self.verify_bound("ceiling", "range_keep_ms", 500)

    def test_ceiling_range_cut_ms(self):
        self.verify_bound("ceiling", "range_cut_ms", 0)

    def test_ceiling_range_lost_ms(self):
        self.verify_bound("ceiling", "range_lost_ms", 1900)

    def test_ceiling_range_fragments(self):
        self.verify_bound("ceiling", "range_fragments", 1)

    def test_ceiling_range_start_gap_ms(self):
        self.verify_bound("ceiling", "range_start_gap_ms", 200)

    def test_ceiling_range_visible_ms(self):
        self.verify_bound("ceiling", "range_visible_ms", 100)

    def test_ceiling_range_line_chars(self):
        self.verify_bound("ceiling", "range_line_chars", 17)

    def test_floor_mean_characters(self):
        self.verify_bound("floor", "mean_characters", 21.25)

    def test_floor_mean_words(self):
        self.verify_bound("floor", "mean_words", 3.75)

    def test_floor_mean_gap_ms(self):
        self.verify_bound("floor", "mean_gap_ms", 500.0)

    def test_floor_mean_keep_ms(self):
        self.verify_bound("floor", "mean_keep_ms", 2050.0)

    def test_floor_mean_cut_ms(self):
        self.verify_bound("floor", "mean_cut_ms", 1900.0)

    def test_floor_mean_lost_ms(self):
        self.verify_bound("floor", "mean_lost_ms", 633.3333333333334)

    def test_floor_mean_fragments(self):
        self.verify_bound("floor", "mean_fragments", 1.3333333333333333)

    def test_floor_mean_start_gap_ms(self):
        self.verify_bound("floor", "mean_start_gap_ms", 866.6666666666666)

    def test_floor_mean_visible_ms(self):
        self.verify_bound("floor", "mean_visible_ms", 1033.3333333333333)

    def test_floor_mean_line_chars(self):
        self.verify_bound("floor", "mean_line_chars", 21.25)

    def test_floor_median_characters(self):
        self.verify_bound("floor", "median_characters", 22.0)

    def test_floor_median_words(self):
        self.verify_bound("floor", "median_words", 4.0)

    def test_floor_median_gap_ms(self):
        self.verify_bound("floor", "median_gap_ms", 500.0)

    def test_floor_median_keep_ms(self):
        self.verify_bound("floor", "median_keep_ms", 2050.0)

    def test_floor_median_cut_ms(self):
        self.verify_bound("floor", "median_cut_ms", 1900)

    def test_floor_median_lost_ms(self):
        self.verify_bound("floor", "median_lost_ms", 0)

    def test_floor_median_fragments(self):
        self.verify_bound("floor", "median_fragments", 1)

    def test_floor_median_start_gap_ms(self):
        self.verify_bound("floor", "median_start_gap_ms", 800)

    def test_floor_median_visible_ms(self):
        self.verify_bound("floor", "median_visible_ms", 1000)

    def test_floor_median_line_chars(self):
        self.verify_bound("floor", "median_line_chars", 22.0)

    def test_floor_p90_characters(self):
        self.verify_bound("floor", "p90_characters", 29)

    def test_floor_p90_words(self):
        self.verify_bound("floor", "p90_words", 5)

    def test_floor_p90_gap_ms(self):
        self.verify_bound("floor", "p90_gap_ms", 500)

    def test_floor_p90_keep_ms(self):
        self.verify_bound("floor", "p90_keep_ms", 2300)

    def test_floor_p90_cut_ms(self):
        self.verify_bound("floor", "p90_cut_ms", 1900)

    def test_floor_p90_lost_ms(self):
        self.verify_bound("floor", "p90_lost_ms", 1900)

    def test_floor_p90_fragments(self):
        self.verify_bound("floor", "p90_fragments", 2)

    def test_floor_p90_start_gap_ms(self):
        self.verify_bound("floor", "p90_start_gap_ms", 1000)

    def test_floor_p90_visible_ms(self):
        self.verify_bound("floor", "p90_visible_ms", 1100)

    def test_floor_p90_line_chars(self):
        self.verify_bound("floor", "p90_line_chars", 29)

    def test_floor_range_characters(self):
        self.verify_bound("floor", "range_characters", 17)

    def test_floor_range_words(self):
        self.verify_bound("floor", "range_words", 3)

    def test_floor_range_gap_ms(self):
        self.verify_bound("floor", "range_gap_ms", 0)

    def test_floor_range_keep_ms(self):
        self.verify_bound("floor", "range_keep_ms", 500)

    def test_floor_range_cut_ms(self):
        self.verify_bound("floor", "range_cut_ms", 0)

    def test_floor_range_lost_ms(self):
        self.verify_bound("floor", "range_lost_ms", 1900)

    def test_floor_range_fragments(self):
        self.verify_bound("floor", "range_fragments", 1)

    def test_floor_range_start_gap_ms(self):
        self.verify_bound("floor", "range_start_gap_ms", 200)

    def test_floor_range_visible_ms(self):
        self.verify_bound("floor", "range_visible_ms", 100)

    def test_floor_range_line_chars(self):
        self.verify_bound("floor", "range_line_chars", 17)

    def test_drift_mean_characters(self):
        self.verify_bound("drift", "mean_characters", 21.25)

    def test_drift_mean_words(self):
        self.verify_bound("drift", "mean_words", 3.75)

    def test_drift_mean_gap_ms(self):
        self.verify_bound("drift", "mean_gap_ms", 500.0)

    def test_drift_mean_keep_ms(self):
        self.verify_bound("drift", "mean_keep_ms", 2050.0)

    def test_drift_mean_cut_ms(self):
        self.verify_bound("drift", "mean_cut_ms", 1900.0)

    def test_drift_mean_lost_ms(self):
        self.verify_bound("drift", "mean_lost_ms", 633.3333333333334)

    def test_drift_mean_fragments(self):
        self.verify_bound("drift", "mean_fragments", 1.3333333333333333)

    def test_drift_mean_start_gap_ms(self):
        self.verify_bound("drift", "mean_start_gap_ms", 866.6666666666666)

    def test_drift_mean_visible_ms(self):
        self.verify_bound("drift", "mean_visible_ms", 1033.3333333333333)

    def test_drift_mean_line_chars(self):
        self.verify_bound("drift", "mean_line_chars", 21.25)

    def test_drift_median_characters(self):
        self.verify_bound("drift", "median_characters", 22.0)

    def test_drift_median_words(self):
        self.verify_bound("drift", "median_words", 4.0)

    def test_drift_median_gap_ms(self):
        self.verify_bound("drift", "median_gap_ms", 500.0)

    def test_drift_median_keep_ms(self):
        self.verify_bound("drift", "median_keep_ms", 2050.0)

    def test_drift_median_cut_ms(self):
        self.verify_bound("drift", "median_cut_ms", 1900)

    def test_drift_median_lost_ms(self):
        self.verify_bound("drift", "median_lost_ms", 0)

    def test_drift_median_fragments(self):
        self.verify_bound("drift", "median_fragments", 1)

    def test_drift_median_start_gap_ms(self):
        self.verify_bound("drift", "median_start_gap_ms", 800)

    def test_drift_median_visible_ms(self):
        self.verify_bound("drift", "median_visible_ms", 1000)

    def test_drift_median_line_chars(self):
        self.verify_bound("drift", "median_line_chars", 22.0)

    def test_drift_p90_characters(self):
        self.verify_bound("drift", "p90_characters", 29)

    def test_drift_p90_words(self):
        self.verify_bound("drift", "p90_words", 5)

    def test_drift_p90_gap_ms(self):
        self.verify_bound("drift", "p90_gap_ms", 500)

    def test_drift_p90_keep_ms(self):
        self.verify_bound("drift", "p90_keep_ms", 2300)

    def test_drift_p90_cut_ms(self):
        self.verify_bound("drift", "p90_cut_ms", 1900)

    def test_drift_p90_lost_ms(self):
        self.verify_bound("drift", "p90_lost_ms", 1900)

    def test_drift_p90_fragments(self):
        self.verify_bound("drift", "p90_fragments", 2)

    def test_drift_p90_start_gap_ms(self):
        self.verify_bound("drift", "p90_start_gap_ms", 1000)

    def test_drift_p90_visible_ms(self):
        self.verify_bound("drift", "p90_visible_ms", 1100)

    def test_drift_p90_line_chars(self):
        self.verify_bound("drift", "p90_line_chars", 29)

    def test_drift_range_characters(self):
        self.verify_bound("drift", "range_characters", 17)

    def test_drift_range_words(self):
        self.verify_bound("drift", "range_words", 3)

    def test_drift_range_gap_ms(self):
        self.verify_bound("drift", "range_gap_ms", 0)

    def test_drift_range_keep_ms(self):
        self.verify_bound("drift", "range_keep_ms", 500)

    def test_drift_range_cut_ms(self):
        self.verify_bound("drift", "range_cut_ms", 0)

    def test_drift_range_lost_ms(self):
        self.verify_bound("drift", "range_lost_ms", 1900)

    def test_drift_range_fragments(self):
        self.verify_bound("drift", "range_fragments", 1)

    def test_drift_range_start_gap_ms(self):
        self.verify_bound("drift", "range_start_gap_ms", 200)

    def test_drift_range_visible_ms(self):
        self.verify_bound("drift", "range_visible_ms", 100)

    def test_drift_range_line_chars(self):
        self.verify_bound("drift", "range_line_chars", 17)
