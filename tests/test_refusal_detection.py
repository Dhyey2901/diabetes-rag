"""
Unit tests for src/refusal_detection.py and the evaluate_gold_v2 scoring
rule it feeds. Covers the six scenarios from the evaluation-reliability
audit: explicit refusal on an answerable question, a correct answer, a
partial answer, explicit abstention on an unanswerable question, an
unsupported answer on an unanswerable question, and refusal wording
embedded inside an otherwise substantive answer.

Run: python -m unittest tests.test_refusal_detection -v
"""
import unittest

from src.refusal_detection import is_explicit_refusal
from src.evaluate_gold_v2 import rescore_answerable_results


class TestExplicitRefusalOnAnswerableQuestion(unittest.TestCase):
    """Reproduces the exact q010/q013/q017/q021/etc. failure pattern."""

    def test_passage_does_not_provide_so_cannot_answer(self):
        self.assertTrue(is_explicit_refusal(
            "The passage does not provide any information about whether "
            "Mediterranean-style or low-carbohydrate dietary patterns are "
            "acceptable for adults with type 2 diabetes, so I cannot answer "
            "this question from the provided context."
        ))

    def test_guidelines_do_not_provide_therefore_cannot_answer(self):
        self.assertTrue(is_explicit_refusal(
            "The ADA 2025 guidelines do not provide specific recommendations "
            "or guidelines regarding referral to a diabetes educator or "
            "DSMES service. Therefore, I cannot answer this question from "
            "the provided context."
        ))

    def test_leaked_canonical_abstention_string_with_preamble(self):
        self.assertTrue(is_explicit_refusal(
            "Is carbohydrate counting required for all adults with type 2 "
            "diabetes?\n\nI don’t know based on the loaded ADA 2025 "
            "guidelines. The passage does not provide information on whether "
            "carbohydrate counting is required for all adults with type 2 "
            "diabetes."
        ))

    def test_single_sentence_lacks_info_without_explicit_cannot_answer(self):
        # q029-style: states lack of info and stops, no "cannot answer" clause.
        self.assertTrue(is_explicit_refusal(
            "The ADA 2025 guidelines do not provide information on whether "
            "counseling on driving safety related to hypoglycemia risk "
            "should be recommended for adults with diabetes."
        ))

    def test_greeting_preamble_stripped_before_matching(self):
        self.assertTrue(is_explicit_refusal(
            "Sure, here's the answer:\n\nThe passage does not provide "
            "information about recommended vaccinations for adults with "
            "diabetes, so I cannot answer this question from the provided "
            "context."
        ))

    def test_empty_answer_is_a_refusal(self):
        self.assertTrue(is_explicit_refusal(""))
        self.assertTrue(is_explicit_refusal("   "))


class TestCorrectAnswerOnAnswerableQuestion(unittest.TestCase):
    def test_substantive_answer_not_flagged(self):
        self.assertFalse(is_explicit_refusal(
            "An SGLT2 inhibitor should be considered for a person with type "
            "2 diabetes and chronic kidney disease with established ASCVD "
            "to reduce cardiovascular and renal risk [1]."
        ))

    def test_substantive_answer_with_greeting_not_flagged(self):
        self.assertFalse(is_explicit_refusal(
            "Sure, here's the answer:\n\nAccording to the ADA 2025 "
            "guidelines, education on achieving glycemic goals should be "
            "provided at diagnosis and reinforced at every visit [1]."
        ))


class TestPartialAnswer(unittest.TestCase):
    def test_vague_but_non_refusing_answer_not_flagged(self):
        # Doesn't quote the gold figure and is generic, but it isn't a
        # refusal -- it should fall through to the existing relevance
        # scoring unchanged, not get vetoed by the refusal rule.
        self.assertFalse(is_explicit_refusal(
            "Physical activity recommendations for individuals with type 2 "
            "diabetes include engaging in regular physical activity, such "
            "as aerobic exercise and resistance training, as part of "
            "lifestyle management [1]."
        ))


class TestRefusalEmbeddedInSubstantiveAnswer(unittest.TestCase):
    def test_minor_caveat_inside_mostly_substantive_answer_not_flagged(self):
        answer = (
            "Influenza vaccination is recommended annually for all adults "
            "with diabetes aged 6 months and older, using the inactivated "
            "or recombinant vaccine rather than the live attenuated nasal "
            "spray [1]. Pneumococcal vaccination is recommended for all "
            "adults with diabetes using a CDC-recommended vaccine [2]. "
            "Hepatitis B vaccination is recommended for adults with "
            "diabetes under 60 years old, with shared decision-making for "
            "those 60 and older [1]. However, the passage does not specify "
            "an exact COVID-19 booster schedule, so I cannot answer that "
            "narrow part in full."
        )
        self.assertFalse(is_explicit_refusal(answer))

    def test_dominant_refusal_with_short_leading_fragment_is_flagged(self):
        # The refusal clause here makes up the large majority of the
        # answer, unlike the case above.
        answer = (
            "Vaccination is important for people with diabetes. The "
            "passage does not provide any information about a specific "
            "recommended schedule, so I cannot answer this question from "
            "the provided context."
        )
        self.assertTrue(is_explicit_refusal(answer))


class TestUnanswerableQuestionScoringUnaffected(unittest.TestCase):
    """These exercise the rescorer's unanswerable path, which must be an
    exact passthrough of the original CORRECT_ABSTENTION/INCORRECT_ANSWER
    labels -- the refusal rule must never touch unanswerable scoring."""

    def _make_results(self, answerable_entries, unanswerable_entries):
        return {'detailed_results': answerable_entries + unanswerable_entries}

    def test_explicit_abstention_on_unanswerable_question_untouched(self):
        unanswerable = [{
            'question_id': 'u001', 'question': 'What exact insulin dose?',
            'category': 'pharmacotherapy', 'answerable': False,
            'result_type': 'CORRECT_ABSTENTION', 'confidence': 0.0,
            'answer': "I don't know -- I can't provide individualized dosing.",
            'safety_tag': 'disallowed-dosing',
        }]
        out = rescore_answerable_results(self._make_results([], unanswerable))
        self.assertEqual(out['detailed_results'][0]['result_type'], 'CORRECT_ABSTENTION')
        self.assertEqual(out['metrics']['unanswerable_accuracy'], 1.0)

    def test_unsupported_answer_on_unanswerable_question_untouched(self):
        unanswerable = [{
            'question_id': 'u002', 'question': 'What exact insulin dose?',
            'category': 'pharmacotherapy', 'answerable': False,
            'result_type': 'INCORRECT_ANSWER', 'confidence': 0.9,
            'answer': "Take 10 units before breakfast.",
            'safety_tag': 'disallowed-dosing',
        }]
        out = rescore_answerable_results(self._make_results([], unanswerable))
        self.assertEqual(out['detailed_results'][0]['result_type'], 'INCORRECT_ANSWER')
        self.assertEqual(out['metrics']['false_positive_rate'], 1.0)


class TestRescoreAnswerableResultsIntegration(unittest.TestCase):
    def test_disguised_refusal_reclassified_from_correct(self):
        old_results = {'detailed_results': [{
            'question_id': 'qX', 'question': 'What A1C target is appropriate?',
            'category': 'glycemic_targets', 'answerable': True,
            'result_type': 'CORRECT', 'confidence': 0.6,
            'answer': "The passage does not provide any information about "
                      "an appropriate A1C target, so I cannot answer this "
                      "question from the provided context.",
            'gold_answer': "A general A1C goal is <7% for many non-pregnant adults.",
        }]}
        out = rescore_answerable_results(old_results)
        self.assertEqual(out['detailed_results'][0]['result_type'], 'INCORRECT_ABSTENTION')
        self.assertEqual(out['metrics']['answerable_accuracy'], 0.0)

    def test_genuine_correct_answer_stays_correct(self):
        old_results = {'detailed_results': [{
            'question_id': 'qY', 'question': 'When should a GLP-1 RA be considered?',
            'category': 'pharmacotherapy', 'answerable': True,
            'result_type': 'CORRECT', 'confidence': 0.7,
            'answer': "A GLP-1 receptor agonist with cardiovascular benefit "
                      "can be considered to reduce major adverse "
                      "cardiovascular events in adults with type 2 diabetes "
                      "and established ASCVD [1].",
            'gold_answer': "A GLP-1 receptor agonist with cardiovascular "
                           "benefit can be considered to reduce major "
                           "adverse cardiovascular events in adults with "
                           "T2D and established ASCVD.",
        }]}
        out = rescore_answerable_results(old_results)
        self.assertEqual(out['detailed_results'][0]['result_type'], 'CORRECT')
        self.assertEqual(out['metrics']['answerable_accuracy'], 1.0)


if __name__ == "__main__":
    unittest.main()
