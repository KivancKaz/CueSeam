import unittest
import cueseam as app


class Review(unittest.TestCase):
    def advice(self, key, sample):
        a = app.Audit([key], explain=True)
        a.check(sample)
        self.assertIn(key, a.report(True)["advice"])
        self.assertNotIn("advice", app.Audit([key]).report(False))

    def test_0_double_space(self):
        self.advice("double-space", 'a  b')

    def test_0_tab(self):
        self.advice("tab", 'a\tb')

    def test_0_nbsp(self):
        self.advice("nbsp", 'a\xa0b')

    def test_0_zero_width(self):
        self.advice("zero-width", 'a\u200bb')

    def test_0_replacement(self):
        self.advice("replacement", 'a�b')

    def test_0_embedded_bom(self):
        self.advice("embedded-bom", 'a\ufeffb')

    def test_0_non_nfc(self):
        self.advice("non-nfc", 'é')

    def test_0_bidi(self):
        self.advice("bidi", 'a\u202eb')

    def test_0_soft_hyphen(self):
        self.advice("soft-hyphen", 'a\xadb')

    def test_0_controls(self):
        self.advice("controls", 'a\x01b')

    def test_0_line_indent(self):
        self.advice("line-indent", ' a')

    def test_0_line_tail(self):
        self.advice("line-tail", 'a \nb')

    def test_0_duplicate_line(self):
        self.advice("duplicate-line", 'abc\nabc')

    def test_0_three_lines(self):
        self.advice("three-lines", 'a\nb\nc')

    def test_0_arrow(self):
        self.advice("arrow", 'a --> b')

    def test_0_html_tag(self):
        self.advice("html-tag", '<i>ok</i>')

    def test_0_ass_tag(self):
        self.advice("ass-tag", '{\\i1}a')

    def test_0_entity(self):
        self.advice("entity", 'a &amp; b')

    def test_0_punctuation_only(self):
        self.advice("punctuation-only", '...')

    def test_0_unbalanced(self):
        self.advice("unbalanced", '[music')

    def test_0_timestamp_text(self):
        self.advice("timestamp-text", 'a 00:01:02.300')

    def test_0_literal_break(self):
        self.advice("literal-break", 'a\\Nb')

    def test_0_space_before_stop(self):
        self.advice("space-before-stop", 'Merhaba !')

    def test_0_repeat_punctuation(self):
        self.advice("repeat-punctuation", 'Ne?!?')

    def test_0_empty_brackets(self):
        self.advice("empty-brackets", 'a []')

    def test_0_index_line(self):
        self.advice("index-line", 'abc\n123')

    def test_0_vtt_header(self):
        self.advice("vtt-header", 'WEBVTT')

    def test_0_markup_break(self):
        self.advice("markup-break", 'a<br/>b')

    def test_0_quote_pair(self):
        self.advice("quote-pair", '"abc')

    def test_0_speaker_only(self):
        self.advice("speaker-only", 'Ada:')

    def test_0_dash_only(self):
        self.advice("dash-only", '–')

    def test_0_repeat_word(self):
        self.advice("repeat-word", 'Test test')

    def span(self, rule, sample, expected):
        audit = app.Audit([rule], positions=True)
        audit.check(sample)
        self.assertEqual(audit.examples[rule], [{"span": expected}])

    def test_1_double_space(self):
        self.span("double-space", 'a  b', [1, 3])

    def test_1_tab(self):
        self.span("tab", 'a\tb', [1, 2])

    def test_1_nbsp(self):
        self.span("nbsp", 'a\xa0b', [1, 2])

    def test_1_zero_width(self):
        self.span("zero-width", 'a\u200bb', [1, 2])

    def test_1_replacement(self):
        self.span("replacement", 'a�b', [1, 2])

    def test_1_embedded_bom(self):
        self.span("embedded-bom", 'a\ufeffb', [1, 2])

    def test_1_non_nfc(self):
        self.span("non-nfc", 'é', [0, 2])

    def test_1_bidi(self):
        self.span("bidi", 'a\u202eb', [1, 2])

    def test_1_soft_hyphen(self):
        self.span("soft-hyphen", 'a\xadb', [1, 2])

    def test_1_controls(self):
        self.span("controls", 'a\x01b', [1, 2])

    def test_1_line_indent(self):
        self.span("line-indent", ' a', [0, 1])

    def test_1_line_tail(self):
        self.span("line-tail", 'a \nb', [1, 2])

    def test_1_duplicate_line(self):
        self.span("duplicate-line", 'abc\nabc', [0, 7])

    def test_1_three_lines(self):
        self.span("three-lines", 'a\nb\nc', [0, 5])

    def test_1_arrow(self):
        self.span("arrow", 'a --> b', [2, 5])

    def test_1_html_tag(self):
        self.span("html-tag", '<i>ok</i>', [0, 3])

    def test_1_ass_tag(self):
        self.span("ass-tag", '{\\i1}a', [0, 5])

    def test_1_entity(self):
        self.span("entity", 'a &amp; b', [2, 7])

    def test_1_punctuation_only(self):
        self.span("punctuation-only", '...', [0, 3])

    def test_1_unbalanced(self):
        self.span("unbalanced", '[music', [0, 6])

    def test_1_timestamp_text(self):
        self.span("timestamp-text", 'a 00:01:02.300', [2, 14])

    def test_1_literal_break(self):
        self.span("literal-break", 'a\\Nb', [1, 3])

    def test_1_space_before_stop(self):
        self.span("space-before-stop", 'Merhaba !', [7, 9])

    def test_1_repeat_punctuation(self):
        self.span("repeat-punctuation", 'Ne?!?', [2, 5])

    def test_1_empty_brackets(self):
        self.span("empty-brackets", 'a []', [2, 4])

    def test_1_index_line(self):
        self.span("index-line", 'abc\n123', [4, 7])

    def test_1_vtt_header(self):
        self.span("vtt-header", 'WEBVTT', [0, 6])

    def test_1_markup_break(self):
        self.span("markup-break", 'a<br/>b', [1, 6])

    def test_1_quote_pair(self):
        self.span("quote-pair", '"abc', [0, 4])

    def test_1_speaker_only(self):
        self.span("speaker-only", 'Ada:', [0, 4])

    def test_1_dash_only(self):
        self.span("dash-only", '–', [0, 1])

    def test_1_repeat_word(self):
        self.span("repeat-word", 'Test test', [0, 9])

    def example(self, key):
        result = app.run_example(key)
        self.assertTrue(result["passed"])
        self.assertIsNotNone(result["span"])
        self.assertNotEqual(result["flagged"], result["clean"])

    def test_2_double_space(self):
        self.example("double-space")

    def test_2_tab(self):
        self.example("tab")

    def test_2_nbsp(self):
        self.example("nbsp")

    def test_2_zero_width(self):
        self.example("zero-width")

    def test_2_replacement(self):
        self.example("replacement")

    def test_2_embedded_bom(self):
        self.example("embedded-bom")

    def test_2_non_nfc(self):
        self.example("non-nfc")

    def test_2_bidi(self):
        self.example("bidi")

    def test_2_soft_hyphen(self):
        self.example("soft-hyphen")

    def test_2_controls(self):
        self.example("controls")

    def test_2_line_indent(self):
        self.example("line-indent")

    def test_2_line_tail(self):
        self.example("line-tail")

    def test_2_duplicate_line(self):
        self.example("duplicate-line")

    def test_2_three_lines(self):
        self.example("three-lines")

    def test_2_arrow(self):
        self.example("arrow")

    def test_2_html_tag(self):
        self.example("html-tag")

    def test_2_ass_tag(self):
        self.example("ass-tag")

    def test_2_entity(self):
        self.example("entity")

    def test_2_punctuation_only(self):
        self.example("punctuation-only")

    def test_2_unbalanced(self):
        self.example("unbalanced")

    def test_2_timestamp_text(self):
        self.example("timestamp-text")

    def test_2_literal_break(self):
        self.example("literal-break")

    def test_2_space_before_stop(self):
        self.example("space-before-stop")

    def test_2_repeat_punctuation(self):
        self.example("repeat-punctuation")

    def test_2_empty_brackets(self):
        self.example("empty-brackets")

    def test_2_index_line(self):
        self.example("index-line")

    def test_2_vtt_header(self):
        self.example("vtt-header")

    def test_2_markup_break(self):
        self.example("markup-break")

    def test_2_quote_pair(self):
        self.example("quote-pair")

    def test_2_speaker_only(self):
        self.example("speaker-only")

    def test_2_dash_only(self):
        self.example("dash-only")

    def test_2_repeat_word(self):
        self.example("repeat-word")

    def test_3_double_space(self):
        import contextlib, io, json
        with contextlib.redirect_stdout(io.StringIO()) as buf, self.assertRaises(SystemExit) as e:
            app.main(["--catalog"])
        self.assertEqual(e.exception.code, 0)
        self.assertEqual([r["rule"] for r in json.loads(buf.getvalue())], sorted(app.AUDITS))

    def test_3_tab(self):
        import contextlib, io, json
        from unittest.mock import patch
        key = next(iter(app.AUDITS))
        with patch.dict(app.EXAMPLES, {key: ("same", "same")}), contextlib.redirect_stdout(io.StringIO()) as buf, self.assertRaises(SystemExit) as e:
            app.main(["--self-test"])
        self.assertEqual(e.exception.code, 1)
        self.assertEqual(json.loads(buf.getvalue())["failed"], [key])
