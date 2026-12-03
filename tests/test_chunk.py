"""
Unit tests for the section- and recommendation-aware chunker in
src/chunk.py.

Run: python -m unittest tests.test_chunk -v
"""
import unittest

from src.chunk import (
    detect_chapter_number,
    find_recommendation_starts,
    find_section_headers,
    build_units,
    split_oversized_unit,
    pack_units_into_chunks,
    TARGET_MAX_WORDS,
)


class TestChapterNumberDetection(unittest.TestCase):
    def test_detects_number_from_first_line(self):
        text = "6. Glycemic Goals and\nHypoglycemia: Standards of Care\n"
        self.assertEqual(detect_chapter_number(text), "6")

    def test_detects_two_digit_number(self):
        text = "10. Cardiovascular Disease and\nRisk Management\n"
        self.assertEqual(detect_chapter_number(text), "10")

    def test_returns_none_when_no_leading_number(self):
        text = "Introduction and Methodology\nSome preamble text.\n"
        self.assertIsNone(detect_chapter_number(text))

    def test_returns_none_on_empty_text(self):
        self.assertIsNone(detect_chapter_number(""))


class TestRecommendationStartDetection(unittest.TestCase):
    def test_finds_simple_and_lettered_recommendations(self):
        lines = ["6.1 Assess glycemic status.", "6.3a An A1C goal of <7%.", "plain text"]
        starts = find_recommendation_starts(lines, "6")
        self.assertEqual(starts, {0, 1})

    def test_does_not_treat_other_chapters_numbers_as_recommendations(self):
        # Numeric table/figure values from OTHER chapters that happen to
        # start a line must not be mistaken for this chapter's own
        # recommendations.
        lines = ["5.4 some unrelated table value", "7.0 another stray number", "6.1 Assess glycemic status."]
        starts = find_recommendation_starts(lines, "6")
        self.assertEqual(starts, {2})

    def test_returns_empty_set_when_chapter_number_unknown(self):
        lines = ["6.1 Assess glycemic status."]
        self.assertEqual(find_recommendation_starts(lines, None), set())


class TestSectionHeaderDetection(unittest.TestCase):
    def test_detects_all_caps_header(self):
        lines = ["GLYCEMIC GOALS", "normal prose line here", "S130", "ASSESSMENT OF GLYCEMIC STATUS"]
        headers = find_section_headers(lines)
        self.assertEqual(headers, {0, 3})

    def test_ignores_page_number_like_lines(self):
        lines = ["S128", "SINT."]
        # "S128" filtered by the leading-digit guard; "SINT." is too short/
        # lacks 4+ consecutive caps in a meaningful way is still 4 chars of
        # caps but under the 8-char minimum length, so neither should match.
        self.assertEqual(find_section_headers(lines), set())


class TestBuildUnitsRecommendationBoundaries(unittest.TestCase):
    def test_single_recommendation_isolated_from_surrounding_prose(self):
        text = (
            "6. Test Chapter\n"
            "GLYCEMIC GOALS\n"
            "Some unrelated preceding discussion about CGM metrics and time in range.\n"
            "6.3a An A1C goal of <7% is appropriate for many nonpregnant adults. A\n"
            "6.4 Based on health care professional judgment, lower levels may be acceptable. B\n"
            "More unrelated trailing discussion about older adults and life expectancy.\n"
        )
        units = build_units(text)
        rec_units = [u for u in units if u["kind"] == "recommendation"]
        self.assertEqual(len(rec_units), 2)
        self.assertEqual(rec_units[0]["recommendation_id"], "6.3a")
        self.assertIn("A1C goal of <7%", rec_units[0]["text"])
        self.assertNotIn("CGM metrics", rec_units[0]["text"])
        self.assertNotIn("older adults", rec_units[1]["text"])

    def test_recommendation_does_not_absorb_unbounded_trailing_discussion(self):
        # Regression test for the 6.21 boundary-corruption bug: a
        # recommendation followed by a long discussion/references section
        # with NO further section header, where a coincidental trailing
        # capital letter deep in that discussion (e.g. an author initial)
        # must not be mistaken for this recommendation's own grade marker.
        # Mirrors the real bug found in Chapter 6: recommendation 6.21 was
        # followed by ~900 lines of discussion/references with no further
        # section header, and a coincidental trailing capital letter in an
        # author citation hundreds of words later ("...Doe A.") was being
        # mistaken for 6.21's own grade marker, swallowing the entire
        # discussion into the recommendation unit.
        plain_filler = "This is unrelated downstream discussion with plain words and no capital letter endings here.\n" * 20
        false_positive_line = "It eventually cites a study by Smith J, Doe A.\n"
        text = (
            "6. Test Chapter\n"
            "PREVENTION\n"
            "6.21 Provide structured education on recognition and management. B\n"
            + plain_filler
            + false_positive_line
        )
        units = build_units(text)
        rec = next(u for u in units if u.get("recommendation_id") == "6.21")
        self.assertLess(len(rec["text"].split()), 30)
        self.assertIn("structured education", rec["text"])
        self.assertNotIn("Smith J", rec["text"])

    def test_multi_clause_recommendation_ends_at_last_grade_letter(self):
        text = (
            "6. Test Chapter\n"
            "GLYCEMIC GOALS\n"
            "6.1 Assess glycemic status by A1C A and/or CGM metrics. B\n"
            "Unrelated discussion follows immediately with no header.\n"
        )
        units = build_units(text)
        rec = next(u for u in units if u.get("recommendation_id") == "6.1")
        self.assertIn("CGM metrics", rec["text"])
        self.assertNotIn("Unrelated discussion", rec["text"])

    def test_chapter_with_no_recommendations_produces_only_prose_units(self):
        text = "Introduction and Methodology\nThis chapter has narrative prose only, no numbered recommendations.\n"
        units = build_units(text)
        self.assertTrue(all(u["kind"] == "prose" for u in units))

    def test_no_text_silently_dropped(self):
        text = (
            "6. Test Chapter\n"
            "GLYCEMIC GOALS\n"
            "Intro paragraph with some words in it.\n"
            "6.3a A1C goal recommendation text here. A\n"
            "Trailing discussion paragraph with more words.\n"
        )
        units = build_units(text)
        total_unit_words = sum(len(u["text"].split()) for u in units)
        # every non-boilerplate word should appear in exactly the right
        # ballpark; loosely check nothing catastrophic was dropped
        source_words = len(text.split())
        self.assertGreater(total_unit_words, source_words * 0.8)


class TestOversizedUnitSplitting(unittest.TestCase):
    def test_small_unit_unchanged(self):
        unit = {"text": "A short sentence. Another one.", "kind": "prose", "section": None, "recommendation_id": None}
        self.assertEqual(split_oversized_unit(unit), [unit])

    def test_large_unit_split_into_multiple_pieces(self):
        sentence = "This is one filler sentence with several words in it. "
        big_text = sentence * 100  # ~1000 words, > 2x TARGET_MAX_WORDS (400)
        unit = {"text": big_text.strip(), "kind": "prose", "section": "X", "recommendation_id": None}
        pieces = split_oversized_unit(unit)
        self.assertGreater(len(pieces), 1)
        for p in pieces:
            self.assertLessEqual(len(p["text"].split()), TARGET_MAX_WORDS + 20)

    def test_split_pieces_carry_overlap(self):
        sentence = "This is one filler sentence with several words in it. "
        big_text = sentence * 100
        unit = {"text": big_text.strip(), "kind": "prose", "section": "X", "recommendation_id": None}
        pieces = split_oversized_unit(unit)
        # the first sentence of piece[1] should also be the last sentence of piece[0]
        last_of_first = pieces[0]["text"].strip().split(". ")[-1]
        self.assertIn(last_of_first.rstrip("."), pieces[1]["text"])

    def test_no_sentence_boundaries_returns_unit_unchanged(self):
        # a single giant run-on "sentence" with no punctuation to split on
        unit = {"text": " ".join(["word"] * 900), "kind": "prose", "section": None, "recommendation_id": None}
        self.assertEqual(split_oversized_unit(unit), [unit])


class TestPacking(unittest.TestCase):
    def test_recommendation_never_split_across_chunks(self):
        units = [
            {"text": " ".join(["prose"] * 300), "kind": "prose", "section": "S", "recommendation_id": None},
            {"text": "6.3a " + " ".join(["word"] * 80) + " A", "kind": "recommendation", "section": "S", "recommendation_id": "6.3a"},
        ]
        chunks = pack_units_into_chunks(units, "SRC", "Section")
        rec_chunks = [c for c in chunks if "6.3a" in c["recommendation_ids"]]
        self.assertEqual(len(rec_chunks), 1)
        self.assertIn("6.3a", rec_chunks[0]["text"])

    def test_chunks_carry_recommendation_and_section_metadata(self):
        units = [
            {"text": "6.3a An A1C goal of <7%.", "kind": "recommendation", "section": "GLYCEMIC GOALS", "recommendation_id": "6.3a"},
        ]
        chunks = pack_units_into_chunks(units, "SRC", "Glycemic Goals and Hypoglycemia")
        self.assertEqual(chunks[0]["recommendation_ids"], ["6.3a"])
        self.assertEqual(chunks[0]["subsection"], "GLYCEMIC GOALS")
        self.assertEqual(chunks[0]["section"], "Glycemic Goals and Hypoglycemia")
        self.assertIn("page", chunks[0])
        self.assertIsNone(chunks[0]["page"])

    def test_empty_units_produce_no_chunks(self):
        self.assertEqual(pack_units_into_chunks([], "SRC", "Section"), [])


if __name__ == "__main__":
    unittest.main()
