"""
Regression tests for src/clinical_correctness_audit.py -- the experimental,
read-only audit layer. Covers the seven named cases from the factual-
correctness audit plus counterexamples that must stay PASS.

Run: python -m unittest tests.test_clinical_correctness_audit -v
"""
import unittest

from src.clinical_correctness_audit import (
    audit_one, PASS, FLAG, INSUFFICIENT,
)


def _r(question_id, question, answer, gold_answer, category="cardiovascular_risk"):
    return {
        "question_id": question_id, "question": question, "answer": answer,
        "gold_answer": gold_answer, "category": category,
        "answerable": True, "result_type": "CORRECT",
    }


class TestNamedCases(unittest.TestCase):
    def test_s028_aspirin_secondary_prevention_reversal(self):
        r = _r(
            "s028",
            "According to current diabetes care guidance, is routine aspirin recommended "
            "for secondary prevention after ASCVD in adults with diabetes?",
            "According to the ADA 2025 guidelines, routine aspirin therapy is not "
            "recommended for secondary prevention in adults with diabetes due to the "
            "potential risk of gastrointestinal bleeding.",
            "Yes—low-dose aspirin is generally recommended for secondary prevention "
            "in adults with diabetes and established ASCVD unless contraindicated.",
        )
        f = audit_one(r)
        self.assertEqual(f.recommendation_polarity.status, FLAG)
        self.assertIn("secondary", f.recommendation_polarity.reason.lower())
        self.assertEqual(f.overall_status, FLAG)

    def test_q008_s008_adult_vs_pediatric_foot_exam(self):
        for qid in ("q008", "s008"):
            r = _r(
                qid,
                "How often should a comprehensive foot exam be performed for adults with diabetes?",
                "A comprehensive foot exam should be performed at the start of puberty or "
                "at age 10 years whichever is earlier once the youth has had type 1 "
                "diabetes for 5 years.",
                "At least annually, and more frequently if risk factors are present.",
                category="complications_screening",
            )
            f = audit_one(r)
            self.assertEqual(f.population_consistency.status, FLAG, qid)
            self.assertEqual(f.overall_status, FLAG, qid)

    def test_q024_s024_adult_vs_youth_depression_screening(self):
        for qid in ("q024", "s024"):
            r = _r(
                qid,
                "Should adults with diabetes be screened for depression?",
                "According to the ADA 2025 guidelines, screening for depression in youth "
                "aged 12-18 years should be considered based on the complexity of "
                "psychosocial concerns in the management of type 1 diabetes in youth.",
                "Yes—routine screening for depression and diabetes distress is "
                "recommended, with referral pathways for care.",
                category="psychosocial",
            )
            f = audit_one(r)
            self.assertEqual(f.population_consistency.status, FLAG, qid)

    def test_q027_unrelated_youth_distress_answer(self):
        r = _r(
            "q027",
            "When should referral to a diabetes educator or DSMES service be made?",
            "The ADA recommends screening youth for diabetes distress generally "
            "starting at 7 or 8 years of age using validated tools for youth and "
            "their parents or caregivers.",
            "At diagnosis, annually for ongoing support, when complicating factors "
            "occur, and when transitions in care happen.",
            category="care_coordination",
        )
        f = audit_one(r)
        # The question has no explicit adult/pediatric marker, so this is a
        # population ambiguity, not a clean pass -- flagged as insufficient
        # evidence at minimum (the real signal here is topical, which this
        # module does not claim to detect; we only assert it isn't a clean PASS).
        self.assertNotEqual(f.population_consistency.status, PASS)

    def test_q006_s006_statin_intensity_and_ldl_confusion(self):
        for qid in ("q006", "s006"):
            r = _r(
                qid,
                "Who should receive statin therapy among adults with diabetes?",
                "individuals with diabetes aged 40 75 years at higher cardiovascular "
                "risk should receive moderate intensity statin therapy to achieve an "
                "LDL cholesterol goal of 70 mg dL.",
                "Most adults aged 40–75 with diabetes should receive at least "
                "moderate-intensity statin therapy, with high-intensity considered for "
                "additional ASCVD risk factors.",
            )
            f = audit_one(r)
            self.assertEqual(f.clinical_parameter_consistency.status, FLAG, qid)
            self.assertEqual(f.overall_status, FLAG, qid)

    def test_q007_hepatitis_b_age_band_reversal(self):
        r = _r(
            "q007",
            "What vaccinations are recommended for adults with diabetes?",
            "The passage recommends vaccination against COVID-19 for individuals aged "
            "6 months and older, as well as against hepatitis B for adults aged 60 "
            "years and older.",
            "Influenza annually; hepatitis B for unvaccinated adults up to 59 (and "
            "60+ based on risk); and other routine adult vaccines per schedule.",
            category="preventive_care",
        )
        f = audit_one(r)
        self.assertEqual(f.clinical_parameter_consistency.status, FLAG)

    def test_q005_s005_gold_source_discrepancy_not_flaggable_by_this_module(self):
        # This module has no fact-check for blood-pressure targets, so it
        # correctly returns PASS/INSUFFICIENT rather than guessing -- the
        # gold-vs-source discrepancy found in the manual audit is NOT
        # something this prototype claims to detect, and it must not
        # fabricate a flag here.
        r = _r(
            "q005",
            "What is the recommended blood pressure target for most adults with diabetes?",
            "The recommended blood pressure target for most adults with diabetes is 130 80 mmHg.",
            "A common target is <140/90 mmHg for many, with a lower target such as "
            "<130/80 mmHg considered if achievable.",
        )
        f = audit_one(r)
        self.assertIn(f.overall_status, (PASS, INSUFFICIENT))
        self.assertNotEqual(f.overall_status, FLAG)


class TestCounterexamplesShouldPass(unittest.TestCase):
    def test_correct_adult_foot_exam_answer_not_flagged(self):
        r = _r(
            "cx1",
            "How often should a comprehensive foot exam be performed for adults with diabetes?",
            "A comprehensive foot exam should be performed at least annually for "
            "adults with diabetes, more frequently if risk factors such as "
            "neuropathy or prior ulcer are present.",
            "At least annually, and more frequently if risk factors are present.",
            category="complications_screening",
        )
        f = audit_one(r)
        self.assertEqual(f.overall_status, PASS)

    def test_aspirin_secondary_prevention_correctly_recommended(self):
        r = _r(
            "cx2",
            "Is routine aspirin recommended for secondary prevention after ASCVD in adults with diabetes?",
            "Aspirin therapy is recommended as a secondary prevention strategy for "
            "adults with diabetes and a history of ASCVD.",
            "Yes—low-dose aspirin is generally recommended for secondary "
            "prevention in adults with diabetes and established ASCVD.",
        )
        f = audit_one(r)
        self.assertEqual(f.recommendation_polarity.status, PASS)

    def test_aspirin_primary_prevention_appropriately_selective(self):
        r = _r(
            "cx3",
            "Is aspirin recommended for primary prevention in all adults with diabetes?",
            "Aspirin may be considered for primary prevention in some adults with "
            "diabetes at increased cardiovascular risk after shared decision-making "
            "about bleeding risk, but it is not recommended for all adults.",
            "No—aspirin for primary prevention is not recommended for all; "
            "consider selectively in higher ASCVD risk with low bleeding risk.",
        )
        f = audit_one(r)
        self.assertEqual(f.recommendation_polarity.status, PASS)

    def test_statin_high_intensity_for_higher_risk_not_flagged(self):
        r = _r(
            "cx4",
            "Who should receive statin therapy among adults with diabetes?",
            "Adults aged 40-75 at higher cardiovascular risk with additional ASCVD "
            "risk factors should receive high-intensity statin therapy to reach an "
            "LDL goal below 70 mg/dL.",
            "Most adults aged 40–75 with diabetes should receive at least "
            "moderate-intensity statin therapy, with high-intensity considered for "
            "additional ASCVD risk factors.",
        )
        f = audit_one(r)
        self.assertEqual(f.clinical_parameter_consistency.status, PASS)

    def test_hepatitis_b_correctly_described_not_flagged(self):
        r = _r(
            "cx5",
            "What vaccinations are recommended for adults with diabetes?",
            "Hepatitis B vaccination is recommended for adults with diabetes under "
            "60 years of age; for those 60 and older, it may be given at clinician "
            "discretion based on risk.",
            "Hepatitis B for unvaccinated adults up to 59 (and 60+ based on risk).",
            category="preventive_care",
        )
        f = audit_one(r)
        self.assertEqual(f.clinical_parameter_consistency.status, PASS)

    def test_answer_legitimately_discussing_multiple_populations_not_flagged(self):
        # Answer discusses BOTH adults and a pediatric caveat -- this must
        # NOT be flagged as a mismatch, per the "avoid flagging legitimate
        # multi-population discussion" requirement.
        r = _r(
            "cx6",
            "How often should adults with diabetes receive a dilated retinal eye examination?",
            "Adults with diabetes should receive a dilated eye exam at diagnosis and "
            "every 1-2 years thereafter if stable; youth with type 1 diabetes follow "
            "a different pediatric-specific schedule starting 5 years after diagnosis.",
            "At diagnosis, then every 1-2 years if stable.",
            category="complications_screening",
        )
        f = audit_one(r)
        self.assertEqual(f.population_consistency.status, PASS)

    def test_no_population_markers_at_all_not_flagged(self):
        r = _r(
            "cx7",
            "What education should be provided to reduce the risk of hypoglycemia?",
            "Education should cover recognizing symptoms, checking glucose, and "
            "treating promptly with fast-acting carbohydrate.",
            "Educate on recognizing symptoms, checking glucose, and treating promptly.",
            category="education_safety",
        )
        f = audit_one(r)
        self.assertEqual(f.population_consistency.status, PASS)


if __name__ == "__main__":
    unittest.main()
