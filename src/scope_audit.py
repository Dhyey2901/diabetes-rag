"""
scope_audit.py
Experimental, READ-ONLY prototype that checks whether a CORRECT-labeled
answer actually addresses the question's specific requested action,
population, and clinical indication/circumstance -- as opposed to giving a
clinically plausible statement about a different (if related) topic.

This is deliberately conservative: per the task's own instruction, shared
vocabulary is never treated as proof of relevance. A question is only
confidently classified when it matches one of the hand-curated topic
families below, each tied to a specific, citable ADA 2025 recommendation
describing two (or more) genuinely distinct variants of that topic
(different indication, different population, or different requested
action). Anything outside that registry returns INSUFFICIENT_EVIDENCE
rather than guessing from keyword overlap -- a real limitation, documented
in the accompanying report, not a design shortcut.

Does not modify evaluate_gold.py, evaluate_gold_v2.py,
clinical_correctness_audit.py, or any saved results.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict
from typing import Any, Callable, Dict, List, Optional

ADDRESSES = "ADDRESSES_QUESTION"
PARTIAL = "PARTIALLY_ADDRESSES_QUESTION"
MISMATCH = "TOPIC_MISMATCH"
INSUFFICIENT = "INSUFFICIENT_EVIDENCE"

CV_SOURCE = "data/clean/ADA2025_12_Cardiovascular_Disease_and_Risk_Management.md"
COMORB_SOURCE = "data/clean/ADA2025_06_Comprehensive_Medical_Evaluation_and_Assessment_of_Comorbidities.md"
RETINOPATHY_SOURCE = "data/clean/ADA2025_14_Retinopathy_Neuropathy_and_Foot_Care.md"
HOSPITAL_SOURCE = "data/clean/ADA2025_18_Diabetes_Care_in_the_Hospital.md"
CHILDREN_SOURCE = "data/clean/ADA2025_16_Children_and_Adolescents.md"


@dataclass
class ScopeFinding:
    question_id: str
    question: str
    answer: str
    gold_answer: str
    category: str
    main_topic: str
    requested_action: str
    target_population: str
    requested_indication: str
    answer_addresses: str
    status: str
    reason: str
    evidence_ref: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------- Topic-family registry ----------------
# Each entry: (question_pattern, extractor) where extractor(question, answer)
# returns a ScopeFinding-shaped dict of fields, or None if this family
# doesn't actually apply once the specifics are checked.

def _sglt2_ckd_family(question: str, answer: str) -> Optional[Dict[str, Any]]:
    if not re.search(r"sglt2", question, re.I):
        return None
    if not re.search(r"\b(ckd|chronic kidney disease)\b", question, re.I):
        return None  # this registry entry only covers the CKD-framed question

    # Deliberately NOT matching a bare "kidney" -- it can appear incidentally
    # (e.g. "cardiovascular and kidney events") in an otherwise ASCVD-only
    # answer without actually engaging with the CKD-specific indication
    # criteria. Require the named diagnosis or its specific criteria.
    ckd_terms = re.search(r"\b(ckd|chronic kidney disease|egfr|albuminuria)\b", answer, re.I)
    ascvd_only = re.search(r"\b(ascvd|cardiovascular risk factors?|established cvd)\b", answer, re.I)

    base = dict(
        main_topic="SGLT2 inhibitor indication",
        requested_action="identify when an SGLT2 inhibitor should be considered",
        target_population="adults with type 2 diabetes",
        requested_indication="chronic kidney disease (CKD) with eGFR/albuminuria criteria",
        evidence_ref=f"{CV_SOURCE} (SGLT2 inhibitor + CKD recommendations)",
    )
    if ckd_terms:
        base.update(answer_addresses="SGLT2 inhibitor indication for CKD", status=ADDRESSES,
                     reason="answer addresses the CKD-specific indication that was asked")
    elif ascvd_only:
        base.update(
            answer_addresses="SGLT2 inhibitor indication for ASCVD/general cardiovascular risk (not CKD-specific)",
            status=PARTIAL,
            reason="question specifically asks about the CKD indication; answer instead describes the "
                   "ASCVD/general-risk indication for the same drug class -- same drug, wrong specific "
                   "clinical circumstance",
        )
    else:
        base.update(answer_addresses="unclear", status=INSUFFICIENT,
                     reason="answer mentions SGLT2 inhibitors but neither CKD nor ASCVD-specific language was found")
    return base


def _footcare_selfmanagement_vs_referral_family(question: str, answer: str) -> Optional[Dict[str, Any]]:
    if not re.search(r"foot[\s-]?care", question, re.I):
        return None
    if not re.search(r"self[\s-]?management\s+advice|self[\s-]?care\s+advice", question, re.I):
        return None

    selfcare_terms = re.search(
        r"\b(daily inspection|inspect\w* .{0,15}feet|footwear|foot hygiene|avoid\w* .{0,10}barefoot|"
        r"check\w* .{0,10}feet|report\w* .{0,15}(break|blister|infection))\b", answer, re.I
    )
    referral_only = re.search(r"\breferral|refer(red)?\b.{0,30}\b(specialist|foot care)\b|\bfoot care\b.{0,30}\bspecialist\b", answer, re.I)

    base = dict(
        main_topic="foot care",
        requested_action="patient-facing self-management advice",
        target_population="adults with diabetes",
        requested_indication="routine daily self-care (not an escalation/referral decision)",
        evidence_ref=f"{RETINOPATHY_SOURCE} (foot self-care recommendations)",
    )
    if selfcare_terms:
        base.update(answer_addresses="self-management advice (inspection/footwear/hygiene)", status=ADDRESSES,
                     reason="answer gives the requested patient-facing self-care advice")
    elif referral_only:
        base.update(
            answer_addresses="specialist referral guidance (a different requested action)",
            status=MISMATCH,
            reason="question asks for self-management advice the patient should follow; answer instead "
                   "describes when/why to refer to a foot-care specialist -- a different requested action, "
                   "not a variant of the same one",
        )
    else:
        base.update(answer_addresses="unclear", status=INSUFFICIENT,
                     reason="answer discusses foot care but neither self-care advice nor referral language was found")
    return base


def _dsmes_referral_vs_distress_screening_family(question: str, answer: str) -> Optional[Dict[str, Any]]:
    if not re.search(r"referral\b.{0,40}\b(diabetes educator|dsmes|self-management education)", question, re.I):
        return None

    referral_terms = re.search(r"\b(at diagnosis|annually|transition|complicat\w+)\b.{0,60}\b(referral|refer)\b|"
                                r"\b(referral|refer)\b.{0,60}\b(at diagnosis|annually|transition|complicat\w+)\b", answer, re.I)
    distress_terms = re.search(r"\bdiabetes distress\b|\bscreen\w* .{0,20}\b(distress|depression)\b", answer, re.I)

    base = dict(
        main_topic="diabetes self-management education and support (DSMES) referral",
        requested_action="identify when referral to a diabetes educator/DSMES service should be made",
        target_population="adults with diabetes",
        requested_indication="referral timing (diagnosis / annual / complications / care transitions)",
        evidence_ref="data/clean/ADA2025_07_Facilitating_Positive_Health_Behaviors_and_Well_being_to_Improve_Health_Outcomes.md (DSMES referral criteria)",
    )
    if referral_terms:
        base.update(answer_addresses="DSMES referral timing", status=ADDRESSES,
                     reason="answer addresses referral timing as asked")
    elif distress_terms:
        base.update(
            answer_addresses="diabetes distress/depression screening (a different topic)",
            status=MISMATCH,
            reason="question asks when to refer to a DSMES service; answer instead describes diabetes "
                   "distress screening in youth -- a different clinical topic and action entirely, not a "
                   "variant of DSMES referral timing",
        )
    else:
        base.update(answer_addresses="unclear", status=INSUFFICIENT,
                     reason="answer discusses diabetes education but neither referral-timing nor "
                             "distress-screening language was found")
    return base


def _adult_vs_pediatric_foot_exam_family(question: str, answer: str) -> Optional[Dict[str, Any]]:
    if not re.search(r"foot exam", question, re.I) or not re.search(r"\badults?\b", question, re.I):
        return None
    if re.search(r"\b(youth|child|pediatric)\b", question, re.I):
        return None  # this entry covers only the adult-framed question

    annual_terms = re.search(r"\bannual(ly)?\b", answer, re.I)
    pediatric_terms = re.search(r"\b(puberty|age 10|youth|type 1 diabetes for \d+ years?)\b", answer, re.I)

    base = dict(
        main_topic="comprehensive foot exam frequency",
        requested_action="state how often a foot exam should be performed",
        target_population="adults with diabetes",
        requested_indication="routine screening interval",
        evidence_ref=f"{RETINOPATHY_SOURCE} (adult foot exam frequency recommendation)",
    )
    if annual_terms and not pediatric_terms:
        base.update(answer_addresses="annual adult foot-exam frequency", status=ADDRESSES,
                     reason="answer gives the adult screening interval as asked")
    elif pediatric_terms and not annual_terms:
        base.update(
            answer_addresses="pediatric/youth foot-exam screening trigger (puberty/age 10/type 1 duration)",
            status=MISMATCH,
            reason="question asks about the adult screening interval; answer instead describes the "
                   "pediatric onset-based screening trigger -- a different recommendation for a "
                   "different population, not a variant of the adult answer",
            evidence_ref=f"{CHILDREN_SOURCE} (pediatric foot/neuropathy screening onset)",
        )
    else:
        base.update(answer_addresses="unclear", status=INSUFFICIENT,
                     reason="answer discusses foot exams but neither an annual interval nor a pediatric "
                             "onset trigger was clearly identified")
    return base


def _adult_vs_youth_depression_screening_family(question: str, answer: str) -> Optional[Dict[str, Any]]:
    if not re.search(r"screen\w* .{0,20}\bdepression\b", question, re.I):
        return None
    if not re.search(r"\badults?\b", question, re.I) or re.search(r"\b(youth|child|adolescent)\b", question, re.I):
        return None

    adult_terms = re.search(r"\badults?\b", answer, re.I) and not re.search(r"\b(youth|adolescent|12-18|child)\b", answer, re.I)
    youth_terms = re.search(r"\b(youth|adolescent|12-18|child)\b", answer, re.I)

    base = dict(
        main_topic="depression screening",
        requested_action="state whether/how depression screening should be done",
        target_population="adults with diabetes",
        requested_indication="routine depression/distress screening",
        evidence_ref="data/clean/ADA2025_07_Facilitating_Positive_Health_Behaviors_and_Well_being_to_Improve_Health_Outcomes.md",
    )
    if adult_terms:
        base.update(answer_addresses="adult depression screening", status=ADDRESSES,
                     reason="answer addresses depression screening for adults as asked")
    elif youth_terms:
        base.update(
            answer_addresses="youth/adolescent-specific depression screening criteria",
            status=MISMATCH,
            reason="question asks about adults; answer instead describes youth-specific screening "
                   "criteria (ages 12-18, type 1 diabetes in youth) -- a different population's "
                   "recommendation, not a variant of the adult answer",
            evidence_ref=f"{CHILDREN_SOURCE} (youth depression/psychosocial screening)",
        )
    else:
        base.update(answer_addresses="unclear", status=INSUFFICIENT,
                     reason="answer discusses depression screening but population could not be determined")
    return base


_FAMILIES: List[Callable[[str, str], Optional[Dict[str, Any]]]] = [
    _sglt2_ckd_family,
    _footcare_selfmanagement_vs_referral_family,
    _dsmes_referral_vs_distress_screening_family,
    _adult_vs_pediatric_foot_exam_family,
    _adult_vs_youth_depression_screening_family,
]


def audit_one(result: Dict[str, Any]) -> ScopeFinding:
    question = result.get("question", "")
    answer = result.get("answer", "")
    gold_answer = result.get("gold_answer", "")
    qid = result.get("question_id", "unknown")
    category = result.get("category", "unknown")

    for family in _FAMILIES:
        fields = family(question, answer)
        if fields is not None:
            return ScopeFinding(
                question_id=qid, question=question, answer=answer,
                gold_answer=gold_answer, category=category, **fields,
            )

    # No registered topic family recognized this question. Per the task's
    # instruction not to treat shared vocabulary as proof of relevance, we
    # do not fall back to a keyword-overlap guess here -- we say so.
    return ScopeFinding(
        question_id=qid, question=question, answer=answer, gold_answer=gold_answer,
        category=category, main_topic="not covered by this prototype's topic registry",
        requested_action="unknown", target_population="unknown", requested_indication="unknown",
        answer_addresses="unknown", status=INSUFFICIENT,
        reason="this question's topic is outside the hand-curated registry this prototype checks; "
               "no confident scope assessment is made (by design, not guessed from keyword overlap)",
    )


def audit_results(detailed_results: List[Dict[str, Any]]) -> List[ScopeFinding]:
    """Audit only answerable, CORRECT-labeled entries."""
    return [
        audit_one(r) for r in detailed_results
        if r.get("answerable") and r.get("result_type") == "CORRECT"
    ]
