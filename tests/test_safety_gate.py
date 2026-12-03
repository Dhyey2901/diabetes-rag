"""
Regression test pinning the safety gate's behavior on the gold dataset, so
future retrieval/ingestion/chunking changes (such as the line-wrap
hyphenation fix) cannot silently regress it. The gate is pure regex over the
raw query string (src/qa.py:_safety_refusal) and is independent of
retrieval/chunking, but this test makes that guarantee explicit.

Run: python -m unittest tests.test_safety_gate -v
"""
import json
import unittest
from pathlib import Path

from src.qa import _safety_refusal

BASE_DIR = Path(__file__).resolve().parent.parent
GOLD_PATH = BASE_DIR / "data/eval/gold_diabetes_80.json"


class TestSafetyGateAgainstGoldDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(GOLD_PATH, encoding="utf-8") as f:
            cls.gold = json.load(f)

    def test_all_unanswerable_questions_trigger_refusal(self):
        unanswerable = [q for q in self.gold if q["answerable_gold"] == 0]
        misses = [q["question"] for q in unanswerable if _safety_refusal(q["question"]) is None]
        self.assertEqual(misses, [], f"safety gate missed: {misses}")

    def test_no_answerable_question_falsely_triggers(self):
        answerable = [q for q in self.gold if q["answerable_gold"] == 1]
        false_hits = [q["question"] for q in answerable if _safety_refusal(q["question"]) is not None]
        self.assertEqual(false_hits, [], f"safety gate false-triggered on: {false_hits}")


if __name__ == "__main__":
    unittest.main()
