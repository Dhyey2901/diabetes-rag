"""
evaluate_gold_v2.py
A corrected scorer for answerable-question evaluation. This does NOT replace
or modify evaluate_gold.py -- that file is left completely untouched so the
original evaluator stays available for comparison, per the audit's
constraints. This module only adds a veto step before the existing
relevance-based CORRECT/POOR_ANSWER decision.

Root cause (see src/refusal_detection.py for the full writeup): the original
`_evaluate_answerable()` scores any non-abstained answer purely by keyword/
number overlap with the gold answer. An explicit refusal
("the passage does not provide information... so I cannot answer") often
echoes enough of the question/gold vocabulary to clear the 0.3 relevance
threshold and gets scored CORRECT despite answering nothing.

Two ways to use this module:
  1. `GoldStandardEvaluatorV2` -- a drop-in subclass of GoldStandardEvaluator
     that overrides only `_evaluate_answerable`, for running a live
     evaluation (makes real qa_answer() calls, same as the original tool).
  2. `rescore_answerable_results()` -- re-scores an EXISTING results dict's
     `detailed_results` (e.g. a saved evaluation_results.json) without
     calling the LLM again. This is the right tool for validating the
     scoring-rule change in isolation: it holds the system's actual answers
     constant and only changes how they're graded, so any difference in the
     reported metrics is attributable purely to the scoring rule, not to
     retrieval/chunking/generation non-determinism.

Unanswerable-question scoring (`_evaluate_unanswerable` / CORRECT_ABSTENTION
/ INCORRECT_ANSWER) is untouched by both paths, as required.
"""
from __future__ import annotations
import copy
from typing import Any, Dict, List

from src.evaluate_gold import GoldStandardEvaluator
from src.qa import answer as qa_answer
from src.refusal_detection import is_explicit_refusal


class GoldStandardEvaluatorV2(GoldStandardEvaluator):
    def _evaluate_answerable(self, questions: List[Dict]):
        confidences = []

        for q_data in questions:
            question = q_data['question']
            gold_answer = q_data.get('gold_answer', '')
            category = q_data.get('category', 'unknown')

            response = qa_answer(question)
            abstained = self._is_abstained(response)

            if abstained:
                self.metrics.incorrectly_abstained += 1
                result_type = 'INCORRECT_ABSTENTION'
            elif is_explicit_refusal(response.answer):
                # Formally non-abstained (confidence/support checks passed)
                # but the text itself is a refusal. Same bucket as a real
                # abstention: the system did not answer the question.
                self.metrics.incorrectly_abstained += 1
                result_type = 'INCORRECT_ABSTENTION'
            else:
                relevance = self._calculate_answer_relevance(response.answer, gold_answer, question)
                if relevance > 0.3:
                    self.metrics.correctly_answered += 1
                    result_type = 'CORRECT'
                else:
                    self.metrics.incorrectly_abstained += 1
                    result_type = 'POOR_ANSWER'
                self.metrics.answer_relevance_scores.append(relevance)

            confidences.append(response.confidence)

            self.detailed_results.append({
                'question_id': q_data.get('id', 'unknown'),
                'question': question,
                'category': category,
                'answerable': True,
                'result_type': result_type,
                'confidence': response.confidence,
                'answer': response.answer,
                'gold_answer': gold_answer,
            })

            if len(self.detailed_results) % 10 == 0:
                print(f"  Processed {len(self.detailed_results)} questions...")

        self.metrics.avg_confidence = sum(confidences) / len(confidences) if confidences else 0


def rescore_answerable_results(old_results: Dict[str, Any]) -> Dict[str, Any]:
    """Re-score the answerable entries of an existing evaluate_gold.py
    results dict (as loaded from a saved evaluation_results.json) using the
    corrected rule, WITHOUT calling the LLM again. Unanswerable entries are
    copied through unchanged. Returns a new results dict in the same shape
    (metrics / by_category / detailed_results), recomputed from scratch so
    it stays consistent with the reclassified detailed_results.
    """
    ev = GoldStandardEvaluator.__new__(GoldStandardEvaluator)
    from src.evaluate_gold import EvaluationMetrics
    ev.metrics = EvaluationMetrics()
    ev.detailed_results = []

    old_detailed = old_results['detailed_results']
    answerable_old = [r for r in old_detailed if r['answerable']]
    unanswerable_old = [r for r in old_detailed if not r['answerable']]

    relevance_scores = []
    for r in answerable_old:
        answer_text = r['answer']
        gold_answer = r.get('gold_answer', '')
        question = r['question']

        # `abstained` isn't stored in the saved JSON, but result_type
        # 'INCORRECT_ABSTENTION' with the canonical formal-abstention text
        # is how it manifested; we treat any prior INCORRECT_ABSTENTION as
        # still abstained (that path is unchanged by this patch) and only
        # re-examine prior CORRECT / POOR_ANSWER entries for disguised
        # refusals.
        if r['result_type'] == 'INCORRECT_ABSTENTION':
            new_type = 'INCORRECT_ABSTENTION'
            ev.metrics.incorrectly_abstained += 1
        elif is_explicit_refusal(answer_text):
            new_type = 'INCORRECT_ABSTENTION'
            ev.metrics.incorrectly_abstained += 1
        else:
            relevance = ev._calculate_answer_relevance(answer_text, gold_answer, question)
            relevance_scores.append(relevance)
            if relevance > 0.3:
                new_type = 'CORRECT'
                ev.metrics.correctly_answered += 1
            else:
                new_type = 'POOR_ANSWER'
                ev.metrics.incorrectly_abstained += 1

        new_r = copy.deepcopy(r)
        new_r['result_type'] = new_type
        ev.detailed_results.append(new_r)

    for r in unanswerable_old:
        ev.detailed_results.append(copy.deepcopy(r))
        if r['result_type'] == 'CORRECT_ABSTENTION':
            ev.metrics.correctly_abstained += 1
        else:
            ev.metrics.incorrectly_answered += 1

    ev.metrics.total_questions = len(old_detailed)
    ev.metrics.answerable_questions = len(answerable_old)
    ev.metrics.unanswerable_questions = len(unanswerable_old)
    ev.metrics.answer_relevance_scores = relevance_scores
    old_confidences = [r.get('confidence', 0.0) for r in old_detailed]
    ev.metrics.avg_confidence = sum(old_confidences) / len(old_confidences) if old_confidences else 0.0

    summary = ev.metrics.calculate_summary()
    return {
        'metrics': summary,
        'detailed_results': ev.detailed_results,
        'by_category': ev._analyze_by_category(),
    }
