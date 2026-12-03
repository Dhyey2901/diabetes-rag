"""
Regression tests for src/scope_audit.py -- the experimental, read-only
question-vs-answer scope audit prototype.

Run: python -m unittest tests.test_scope_audit -v
"""
import unittest

from src.scope_audit import audit_one, ADDRESSES, PARTIAL, MISMATCH, INSUFFICIENT


def _r(question_id, question, answer, gold_answer, category="pharmacotherapy"):
    return {
        "question_id": question_id, "question": question, "answer": answer,
        "gold_answer": gold_answer, "category": category,
        "answerable": True, "result_type": "CORRECT",
    }


class TestNamedCases(unittest.TestCase):
    def test_s012_sglt2_ckd_vs_ascvd(self):
        r = _r(
            "s012",
            "Considering comorbidity risks and routine follow-up, when should an "
            "SGLT2 inhibitor be considered for a person with type 2 diabetes and "
            "chronic kidney disease (CKD)?",
            "According to the ADA 2025 guidelines, individuals with type 2 diabetes "
            "and established ASCVD or multiple risk factors for ASCVD should be "
            "considered for an SGLT2 inhibitor with demonstrated cardiovascular benefit.",
            "For adults with type 2 diabetes and CKD, an SGLT2 inhibitor is "
            "recommended to improve kidney and cardiovascular outcomes when eGFR "
            "and albuminuria criteria are met.",
        )
        f = audit_one(r)
        self.assertEqual(f.status, PARTIAL)
        self.assertIn("ckd", f.requested_indication.lower())

    def test_s017_footcare_selfmanagement_vs_referral(self):
        r = _r(
            "s017",
            "As per evidence-based standards, what foot-care self-management "
            "advice should be given?",
            "The ADA 2025 guidelines recommend that people with diabetes be "
            "educated on the importance of referrals to foot care specialists. "
            "They also recommend that people with diabetes and foot disease lack "
            "awareness of their risk.",
            "Daily inspection, appropriate footwear, foot hygiene, prompt "
            "reporting of breaks in skin or infection signs, and avoidance of "
            "barefoot walking.",
            category="education_safety",
        )
        f = audit_one(r)
        self.assertEqual(f.status, MISMATCH)

    def test_q027_dsmes_referral_vs_youth_distress(self):
        r = _r(
            "q027",
            "When should referral to a diabetes educator or DSMES service be made?",
            "The ADA recommends screening youth for diabetes distress generally "
            "starting at 7 or 8 years of age using validated tools for youth and "
            "their parents or caregivers.",
            "At diagnosis, annually for ongoing support, when complicating "
            "factors occur, and when transitions in care happen.",
            category="care_coordination",
        )
        f = audit_one(r)
        self.assertEqual(f.status, MISMATCH)


class TestCounterexamplesLegitimateAdjacentCoverage(unittest.TestCase):
    def test_sglt2_ckd_answer_also_mentioning_ascvd_still_addresses(self):
        # Legitimately covers both the requested CKD indication and the
        # adjacent ASCVD context -- must not be penalized for that.
        r = _r(
            "cx1",
            "When should an SGLT2 inhibitor be considered for a person with type "
            "2 diabetes and chronic kidney disease (CKD)?",
            "An SGLT2 inhibitor is recommended for adults with type 2 diabetes "
            "and CKD when eGFR and albuminuria criteria are met, and is also "
            "beneficial for those with established ASCVD.",
            "For adults with type 2 diabetes and CKD, an SGLT2 inhibitor is "
            "recommended when eGFR and albuminuria criteria are met.",
        )
        f = audit_one(r)
        self.assertEqual(f.status, ADDRESSES)

    def test_footcare_answer_with_both_selfcare_and_referral_addresses(self):
        r = _r(
            "cx2",
            "What foot-care self-management advice should be given?",
            "Patients should perform daily foot inspection, wear proper "
            "footwear, maintain foot hygiene, avoid walking barefoot, and "
            "promptly report any skin breaks; referral to a foot specialist "
            "is appropriate if risk factors are present.",
            "Daily inspection, appropriate footwear, foot hygiene, prompt "
            "reporting of breaks in skin, and avoidance of barefoot walking.",
            category="education_safety",
        )
        f = audit_one(r)
        self.assertEqual(f.status, ADDRESSES)

    def test_adult_foot_exam_correctly_answered(self):
        r = _r(
            "cx3",
            "How often should a comprehensive foot exam be performed for adults with diabetes?",
            "A comprehensive foot exam should be performed annually for adults "
            "with diabetes, more frequently if risk factors are present.",
            "At least annually, and more frequently if risk factors are present.",
            category="complications_screening",
        )
        f = audit_one(r)
        self.assertEqual(f.status, ADDRESSES)

    def test_adult_depression_screening_correctly_answered(self):
        r = _r(
            "cx4",
            "Should adults with diabetes be screened for depression?",
            "Yes, adults with diabetes should be routinely screened for "
            "depression and diabetes distress, with referral pathways available.",
            "Yes, routine screening for depression and diabetes distress is recommended.",
            category="psychosocial",
        )
        f = audit_one(r)
        self.assertEqual(f.status, ADDRESSES)

    def test_dsmes_referral_timing_correctly_answered(self):
        r = _r(
            "cx5",
            "When should referral to a diabetes educator or DSMES service be made?",
            "Referral to a DSMES service should be made at diagnosis, annually "
            "thereafter, when complications arise, and during transitions in care.",
            "At diagnosis, annually for ongoing support, when complicating "
            "factors occur, and when transitions in care happen.",
            category="care_coordination",
        )
        f = audit_one(r)
        self.assertEqual(f.status, ADDRESSES)


class TestUnregisteredTopicReturnsInsufficientEvidence(unittest.TestCase):
    def test_unrelated_topic_not_guessed(self):
        r = _r(
            "cx6",
            "What is the recommended blood pressure target for most adults with diabetes?",
            "The recommended blood pressure target for most adults with diabetes is 130/80 mmHg.",
            "A common target is <140/90 mmHg for many, with a lower target "
            "such as <130/80 mmHg considered if achievable.",
            category="cardiovascular_risk",
        )
        f = audit_one(r)
        self.assertEqual(f.status, INSUFFICIENT)
        self.assertEqual(f.main_topic, "not covered by this prototype's topic registry")


if __name__ == "__main__":
    unittest.main()
