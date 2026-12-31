import unittest
import cueseam as app


class Checks(unittest.TestCase):
    def verify(self, rule, sample):
        audit = app.Audit([rule, rule])
        audit.check("demo/clean.txt", index=0)
        for i in range(1, 14):
            audit.check(sample, index=i)
        self.assertEqual(audit.counts[rule], 13)
        self.assertEqual(audit.examples[rule], [dict(index=i) for i in range(1, 11)])
        self.assertNotIn("examples", audit.report(True))

    def test_double_space(self):
        self.verify("double-space", 'a  b')

    def test_tab(self):
        self.verify("tab", 'a\tb')

    def test_nbsp(self):
        self.verify("nbsp", 'a\xa0b')

    def test_zero_width(self):
        self.verify("zero-width", 'a\u200bb')

    def test_replacement(self):
        self.verify("replacement", 'a�b')

    def test_embedded_bom(self):
        self.verify("embedded-bom", 'a\ufeffb')

    def test_non_nfc(self):
        self.verify("non-nfc", 'é')

    def test_bidi(self):
        self.verify("bidi", 'a\u202eb')

    def test_soft_hyphen(self):
        self.verify("soft-hyphen", 'a\xadb')

    def test_controls(self):
        self.verify("controls", 'a\x01b')

    def test_line_indent(self):
        self.verify("line-indent", ' a')

    def test_line_tail(self):
        self.verify("line-tail", 'a \nb')

    def test_duplicate_line(self):
        self.verify("duplicate-line", 'abc\nabc')

    def test_three_lines(self):
        self.verify("three-lines", 'a\nb\nc')

    def test_arrow(self):
        self.verify("arrow", 'a --> b')

    def test_html_tag(self):
        self.verify("html-tag", '<i>ok</i>')

    def test_ass_tag(self):
        self.verify("ass-tag", '{\\i1}a')

    def test_entity(self):
        self.verify("entity", 'a &amp; b')

    def test_punctuation_only(self):
        self.verify("punctuation-only", '...')

    def test_unbalanced(self):
        self.verify("unbalanced", '[music')

    def test_timestamp_text(self):
        self.verify("timestamp-text", 'a 00:01:02.300')

    def test_literal_break(self):
        self.verify("literal-break", 'a\\Nb')

    def test_space_before_stop(self):
        self.verify("space-before-stop", 'Merhaba !')

    def test_repeat_punctuation(self):
        self.verify("repeat-punctuation", 'Ne?!?')

    def test_empty_brackets(self):
        self.verify("empty-brackets", 'a []')

    def test_index_line(self):
        self.verify("index-line", 'abc\n123')

    def test_vtt_header(self):
        self.verify("vtt-header", 'WEBVTT')

    def test_markup_break(self):
        self.verify("markup-break", 'a<br/>b')

    def test_quote_pair(self):
        self.verify("quote-pair", '"abc')

    def test_speaker_only(self):
        self.verify("speaker-only", 'Ada:')

    def test_dash_only(self):
        self.verify("dash-only", '–')

    def test_repeat_word(self):
        self.verify("repeat-word", 'Test test')
