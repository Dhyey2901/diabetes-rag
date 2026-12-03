"""
Unit tests for the PDF line-wrap hyphenation fix in src/ingest.py.

Covers: rejoining line-wrap artifacts ("nonpreg-\\nnant" -> "nonpregnant"),
preserving genuine hyphenated compounds that happen to wrap at their own
hyphen ("self-\\nmanagement" -> "self-management"), multiple line breaks /
whitespace variations, and leaving ordinary text untouched.

Run: python -m unittest tests.test_ingest_hyphenation -v
"""
import unittest

from src.ingest import clean_text, _find_inline_hyphen_compounds


class TestLineWrapArtifactRejoined(unittest.TestCase):
    def test_simple_linewrap_artifact(self):
        text = "many nonpreg-\nnant adults"
        self.assertEqual(clean_text(text), "many nonpregnant adults")

    def test_artifact_with_no_known_compounds_passed(self):
        # Default (no known_compounds given) treats any line-wrap hyphen as
        # an artifact, since there is no evidence it's a real compound.
        text = "dia-\nbetes care"
        self.assertEqual(clean_text(text), "diabetes care")


class TestGenuineHyphenatedCompoundsPreserved(unittest.TestCase):
    def test_known_compound_keeps_hyphen_when_wrapped(self):
        text = "diabetes self-\nmanagement education"
        known = {("self", "management")}
        self.assertEqual(clean_text(text, known), "diabetes self-management education")

    def test_unknown_pair_without_compound_evidence_is_still_rejoined(self):
        # Same shape as the compound case, but without corpus evidence that
        # "self-management" is a real compound, so it falls back to the
        # artifact (hyphen-dropped) behavior.
        text = "diabetes self-\nmanagement education"
        self.assertEqual(clean_text(text), "diabetes selfmanagement education")

    def test_inline_hyphen_never_touched_regardless_of_known_compounds(self):
        # Ordinary hyphenated terms not split across a line break must be
        # left completely alone.
        text = "diabetes self-management education"
        self.assertEqual(clean_text(text, set()), text)
        self.assertEqual(clean_text(text, {("self", "management")}), text)


class TestMultipleLineBreaksAndWhitespaceVariations(unittest.TestCase):
    def test_blank_line_between_wrap_fragments(self):
        text = "nonpreg-\n\nnant adults"
        self.assertEqual(clean_text(text), "nonpregnant adults")

    def test_trailing_space_before_newline(self):
        text = "nonpreg- \nnant adults"
        self.assertEqual(clean_text(text), "nonpregnant adults")

    def test_leading_whitespace_on_continuation_line(self):
        text = "nonpreg-\n  nant adults"
        self.assertEqual(clean_text(text), "nonpregnant adults")

    def test_tabs_and_blank_lines_combined(self):
        text = "nonpreg-\t\n\n\t nant adults"
        self.assertEqual(clean_text(text), "nonpregnant adults")

    def test_known_compound_survives_whitespace_variations(self):
        text = "long-  \n\n  term care"
        self.assertEqual(clean_text(text, {("long", "term")}), "long-term care")


class TestNormalTextUnchanged(unittest.TestCase):
    def test_plain_sentence_unaffected(self):
        text = "The patient has type 2 diabetes and well-controlled blood pressure."
        self.assertEqual(clean_text(text), text)

    def test_numbers_and_punctuation_unaffected(self):
        text = "6.3a An A1C goal of <7% (<53 mmol/mol) is appropriate for many adults."
        self.assertEqual(clean_text(text), text)

    def test_no_hyphens_at_all(self):
        text = "Ongoing diabetes self management education is critical."
        self.assertEqual(clean_text(text), text)


class TestFindInlineHyphenCompounds(unittest.TestCase):
    def test_detects_inline_compound(self):
        text = "diabetes self-management education and self-management support"
        pairs = _find_inline_hyphen_compounds(text)
        self.assertIn(("self", "management"), pairs)

    def test_does_not_detect_linewrap_hyphen_as_inline(self):
        text = "many nonpreg-\nnant adults"
        pairs = _find_inline_hyphen_compounds(text)
        self.assertNotIn(("nonpreg", "nant"), pairs)


if __name__ == "__main__":
    unittest.main()
