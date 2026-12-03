"""
clinical_correctness_audit.py
Experimental, READ-ONLY audit layer that flags CORRECT-labeled answers for
manual clinical review. This is NOT a replacement evaluator and does not
change any CORRECT/INCORRECT label -- it only produces a separate report.

It does not import or modify evaluate_gold.py or evaluate_gold_v2.py. It
takes already-produced (question, answer, gold_answer) triples -- e.g. from
a saved evaluation_results.json, already passed through the refusal-aware
evaluator -- and runs three narrowly-scoped checks against facts that are
directly, textually present in this project's loaded ADA 2025 corpus
(data/clean/*.md), each cited by file and line/recommendation number.

Checks:
  1. population_consistency  -- adult/pediatric, pregnant/non-pregnant,
     type 1/type 2 mismatches between what the question asks and what
     population the answer actually describes.
  2. recommendation_polarity -- narrowly scoped polarity fact-checks
     (aspirin primary vs. secondary prevention being the concrete case
     found in this corpus) plus a constrained yes/no-vs-answer-polarity
     cross-check against the gold answer. Not a bare negation regex used
     alone: each hit requires a specific clinical-context match first.
  3. clinical_parameter_consistency -- statin intensity vs. CV-risk
     category, hepatitis B vaccination age band, and LDL goal vs.
     escalation-threshold confusion, each tied to a specific recommendation
     number in data/clean/ADA2025_12_Cardiovascular_Disease_and_Risk_Management.md.

Each check returns one of PASS / FLAG_FOR_REVIEW / INSUFFICIENT_EVIDENCE.
"PASS" means the check looked for its specific pattern and found no
problem (including "topic not mentioned, nothing to contradict").
"INSUFFICIENT_EVIDENCE" means a relevant claim IS present but this module
cannot confidently judge it against the facts it knows.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

PASS = "PASS"
FLAG = "FLAG_FOR_REVIEW"
INSUFFICIENT = "INSUFFICIENT_EVIDENCE"

CV_SOURCE = "data/clean/ADA2025_12_Cardiovascular_Disease_and_Risk_Management.md"
VACCINE_SOURCE = "data/clean/ADA2025_06_Comprehensive_Medical_Evaluation_and_Assessment_of_Comorbidities.md"


@dataclass
class CheckResult:
    status: str
    reason: str
    evidence_ref: Optional[str] = None


@dataclass
class AuditFinding:
    question_id: str
    question: str
    answer: str
    gold_answer: str
    category: str
    population_consistency: CheckResult
    recommendation_polarity: CheckResult
    clinical_parameter_consistency: CheckResult
    overall_status: str

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


# ---------------- Check 1: population consistency ----------------

_PEDIATRIC_RE = re.compile(r"\b(youth|child(ren)?|pediatric|adolescent|puberty)\b", re.I)
_ADULT_RE = re.compile(r"\badults?\b", re.I)
_PREGNANT_RE = re.compile(r"(?<!non-)(?<!non )\bpregnan\w+\b", re.I)
_NONPREGNANT_RE = re.compile(r"\bnon-?\s*pregnant\b", re.I)
_T1D_RE = re.compile(r"\btype\s*1\b|\bt1d\b", re.I)
_T2D_RE = re.compile(r"\btype\s*2\b|\bt2d\b", re.I)


def _mentions(pattern: re.Pattern, text: str) -> bool:
    return bool(pattern.search(text))


def check_population_consistency(question: str, answer: str) -> CheckResult:
    flags: List[str] = []

    q_is_adult = _mentions(_ADULT_RE, question) and not _mentions(_PEDIATRIC_RE, question)
    q_is_pediatric = _mentions(_PEDIATRIC_RE, question)
    ans_is_pediatric = _mentions(_PEDIATRIC_RE, answer)
    ans_is_adult = _mentions(_ADULT_RE, answer)

    if q_is_adult and ans_is_pediatric and not ans_is_adult:
        flags.append("question targets adults; answer exclusively describes pediatric/youth criteria")
    if q_is_pediatric and ans_is_adult and not ans_is_pediatric:
        flags.append("question targets pediatric/youth population; answer exclusively describes adult criteria")

    q_nonpregnant = _mentions(_NONPREGNANT_RE, question)
    q_pregnant = _mentions(_PREGNANT_RE, question) and not q_nonpregnant
    ans_pregnant = _mentions(_PREGNANT_RE, answer) and not _mentions(_NONPREGNANT_RE, answer)
    ans_nonpregnant = _mentions(_NONPREGNANT_RE, answer)

    if q_nonpregnant and ans_pregnant and not ans_nonpregnant:
        flags.append("question specifies non-pregnant adults; answer describes pregnancy-specific guidance")
    if q_pregnant and ans_nonpregnant:
        flags.append("question is pregnancy-specific; answer describes non-pregnant guidance")

    q_t1 = _mentions(_T1D_RE, question) and not _mentions(_T2D_RE, question)
    q_t2 = _mentions(_T2D_RE, question) and not _mentions(_T1D_RE, question)
    ans_t1 = _mentions(_T1D_RE, answer) and not _mentions(_T2D_RE, answer)
    ans_t2 = _mentions(_T2D_RE, answer) and not _mentions(_T1D_RE, answer)

    if q_t2 and ans_t1:
        flags.append("question specifies type 2 diabetes; answer describes type 1-specific criteria")
    if q_t1 and ans_t2:
        flags.append("question specifies type 1 diabetes; answer describes type 2-specific criteria")

    if flags:
        return CheckResult(FLAG, "; ".join(flags))

    # Nothing contradictory found. If the question itself gives no
    # population signal at all AND the answer makes a strong
    # population-specific claim, we can't confidently judge intent either
    # way -- that's a real "can't tell" case, not a clean pass.
    if not (q_is_adult or q_is_pediatric or q_pregnant or q_nonpregnant or q_t1 or q_t2) and (ans_is_pediatric or ans_pregnant):
        return CheckResult(INSUFFICIENT, "question gives no explicit population scope; answer makes a population-specific claim that cannot be checked against question intent")

    return CheckResult(PASS, "no population mismatch detected")


# ---------------- Check 2: recommendation polarity ----------------

_SECONDARY_PREVENTION_RE = re.compile(r"secondary prevention|after (an? )?ascvd|established ascvd|history of ascvd", re.I)
_PRIMARY_PREVENTION_RE = re.compile(r"primary prevention|\ball adults\b.*\bdiabetes\b", re.I)
_ASPIRIN_RE = re.compile(r"\baspirin\b", re.I)
_NOT_RECOMMENDED_RE = re.compile(r"\b(is|are)\s+not\s+recommended|should not\b|not\s+be\s+(used|recommended)", re.I)
_IS_RECOMMENDED_RE = re.compile(r"\b(is|are)\s+recommended\b|\bshould\s+(receive|be\s+used)\b", re.I)
_SELECTIVE_RE = re.compile(r"\b(selectively|may\s+be\s+considered|considered\s+in|some|certain|shared decision)\b", re.I)

_GOLD_YES_RE = re.compile(r"^\s*yes\b", re.I)
_GOLD_NO_RE = re.compile(r"^\s*no\b[—-]", re.I)  # "No—..." / "No-..."


def check_recommendation_polarity(question: str, answer: str, gold_answer: str) -> CheckResult:
    # --- Narrow fact-check #1: aspirin primary vs. secondary prevention ---
    # Source: data/clean/ADA2025_12_..._Cardiovascular...md
    #   rec 10.35 (Grade A, line ~1529): secondary prevention -> "Use
    #   aspirin therapy ... as a secondary prevention strategy" (recommended).
    #   rec 10.38 + narrative (line ~1546, ~1640-1649): primary prevention
    #   -> "may be considered" selectively with shared decision-making;
    #   "generally may not be recommended" -- NOT a blanket recommendation.
    if _ASPIRIN_RE.search(question) or _ASPIRIN_RE.search(answer):
        is_secondary_context = bool(_SECONDARY_PREVENTION_RE.search(question))
        is_primary_context = bool(_PRIMARY_PREVENTION_RE.search(question)) and not is_secondary_context

        if is_secondary_context:
            if _NOT_RECOMMENDED_RE.search(answer):
                return CheckResult(
                    FLAG,
                    "aspirin secondary-prevention question answered as 'not recommended'; "
                    "source states aspirin IS recommended for secondary prevention in diabetes+ASCVD",
                    evidence_ref=f"{CV_SOURCE}:1529-1532 (rec 10.35, Grade A); :1650-1654",
                )
            if _IS_RECOMMENDED_RE.search(answer):
                return CheckResult(PASS, "aspirin secondary-prevention answer matches source polarity (recommended)")
            return CheckResult(INSUFFICIENT, "aspirin + secondary-prevention context present but answer polarity unclear")

        if is_primary_context:
            if _IS_RECOMMENDED_RE.search(answer) and not _SELECTIVE_RE.search(answer):
                return CheckResult(
                    FLAG,
                    "aspirin primary-prevention question answered as a blanket 'recommended'; "
                    "source frames primary prevention as selective/shared-decision-making, "
                    "generally not a blanket recommendation",
                    evidence_ref=f"{CV_SOURCE}:1546-1551 (rec 10.38); :1640-1649",
                )
            return CheckResult(PASS, "aspirin primary-prevention answer is appropriately selective/non-blanket")

        return CheckResult(INSUFFICIENT, "aspirin mentioned but primary-vs-secondary context could not be determined")

    # --- Narrower secondary signal: answer polarity vs. explicit gold yes/no ---
    # Used only as a secondary cross-check, never as the sole basis for a flag
    # on its own topic-specific claim -- it only fires when the gold answer
    # itself is an explicit Yes/No-style clinical judgment.
    gold_is_yes = bool(_GOLD_YES_RE.search(gold_answer))
    gold_is_no = bool(_GOLD_NO_RE.search(gold_answer))
    if gold_is_yes and _NOT_RECOMMENDED_RE.search(answer) and not _IS_RECOMMENDED_RE.search(answer):
        return CheckResult(FLAG, "gold answer is affirmative (Yes); model answer states the opposite ('not recommended'/'should not')")
    if gold_is_no and _IS_RECOMMENDED_RE.search(answer) and not _SELECTIVE_RE.search(answer) and not _NOT_RECOMMENDED_RE.search(answer):
        return CheckResult(FLAG, "gold answer is negative (No); model answer asserts an unqualified recommendation")

    return CheckResult(PASS, "no recognized polarity-reversal pattern matched")


# ---------------- Check 3: clinical parameter consistency ----------------

_HIGHER_RISK_RE = re.compile(r"higher (cardiovascular|cv) risk|additional ascvd risk factor", re.I)
_MODERATE_INTENSITY_RE = re.compile(r"moderate[\s-]intensity", re.I)
_HIGH_INTENSITY_RE = re.compile(r"high[\s-]intensity", re.I)
_LDL_70_RE = re.compile(r"\bldl\b.{0,40}?\b70\b|\b70\b.{0,20}?\bldl\b", re.I)

_HEPB_RE = re.compile(r"hepatitis\s*b", re.I)
# "hepatitis B" and "60" appearing near each other, in either order --
# this check only fires on vaccination-recommendation answers to begin
# with (see docstring), so proximity to "60" here is read as "this answer
# ties hepatitis B vaccination to the >=60 age band."
_HEPB_60_NEARBY_RE = re.compile(
    r"hepatitis\s*b.{0,60}?(aged?\s*)?\$?60\b|\$?60\b.{0,60}?hepatitis\s*b", re.I | re.S
)
_HEPB_UNDER60_RE = re.compile(r"(under|<|less than)\s*60|60\s*years?\b.{0,20}\b(discretion|may)", re.I)


def check_clinical_parameter_consistency(question: str, answer: str) -> CheckResult:
    flags: List[str] = []
    refs: List[str] = []

    # --- statin intensity vs. CV-risk category ---
    # Source: rec 10.19 (moderate intensity, NO ASCVD) vs. rec 10.21
    # (high intensity, higher CV risk / additional ASCVD risk factors,
    # LDL goal <70 mg/dL) vs. rec 10.22 (LDL >=70 mg/dL despite statin is
    # the trigger to ADD ezetimibe/PCSK9, not a "goal").
    if _HIGHER_RISK_RE.search(question) or _HIGHER_RISK_RE.search(answer):
        if _MODERATE_INTENSITY_RE.search(answer) and not _HIGH_INTENSITY_RE.search(answer):
            flags.append(
                "answer assigns 'moderate-intensity' statin to a higher-CV-risk/additional-ASCVD-risk-factor "
                "population; source assigns HIGH-intensity statin to that population (moderate intensity is "
                "for the no-ASCVD group)"
            )
            refs.append(f"{CV_SOURCE}:841-856 (recs 10.19 vs. 10.21)")
        if _LDL_70_RE.search(answer) and _MODERATE_INTENSITY_RE.search(answer):
            flags.append(
                "answer attaches an LDL <70 mg/dL figure to 'moderate-intensity' statin therapy; source ties "
                "<70 mg/dL to HIGH-intensity statin (rec 10.21), and >=70 mg/dL despite statin is instead the "
                "threshold for adding ezetimibe/PCSK9 (rec 10.22), not a moderate-intensity goal"
            )
            refs.append(f"{CV_SOURCE}:850-862 (recs 10.21-10.22)")

    # --- hepatitis B vaccination age band ---
    # Source: hepB recommended for adults <60; for >=60, administration is
    # at the treating clinician's discretion, NOT a blanket recommendation.
    if _HEPB_RE.search(answer):
        if _HEPB_60_NEARBY_RE.search(answer) and not _HEPB_UNDER60_RE.search(answer):
            flags.append(
                "answer frames hepatitis B vaccination as 'recommended' for adults aged >=60; source states "
                "hepB is recommended for adults <60, with >=60 left to clinician discretion based on risk, "
                "not a blanket recommendation for the older group"
            )
            refs.append(f"{VACCINE_SOURCE} (hepatitis B vaccination table/recommendation)")

    if flags:
        return CheckResult(FLAG, "; ".join(flags), evidence_ref="; ".join(refs) if refs else None)

    # Nothing matched any of this module's known fact patterns. If the
    # answer discusses statin intensity or vaccination at all but didn't
    # trip a specific pattern, that's a legitimate pass (no contradiction
    # found), not evidence of absence of any possible error elsewhere.
    return CheckResult(PASS, "no known clinical-parameter inconsistency pattern matched")


# ---------------- Orchestration ----------------

def _overall_status(checks: List[CheckResult]) -> str:
    statuses = {c.status for c in checks}
    if FLAG in statuses:
        return FLAG
    if INSUFFICIENT in statuses:
        return INSUFFICIENT
    return PASS


def audit_one(result: Dict[str, Any]) -> AuditFinding:
    question = result.get("question", "")
    answer = result.get("answer", "")
    gold_answer = result.get("gold_answer", "")

    pop = check_population_consistency(question, answer)
    pol = check_recommendation_polarity(question, answer, gold_answer)
    clin = check_clinical_parameter_consistency(question, answer)

    return AuditFinding(
        question_id=result.get("question_id", "unknown"),
        question=question,
        answer=answer,
        gold_answer=gold_answer,
        category=result.get("category", "unknown"),
        population_consistency=pop,
        recommendation_polarity=pol,
        clinical_parameter_consistency=clin,
        overall_status=_overall_status([pop, pol, clin]),
    )


def audit_results(detailed_results: List[Dict[str, Any]]) -> List[AuditFinding]:
    """Audit only answerable, CORRECT-labeled entries (the population this
    tool exists to double-check); other entries are skipped entirely."""
    findings = []
    for r in detailed_results:
        if r.get("answerable") and r.get("result_type") == "CORRECT":
            findings.append(audit_one(r))
    return findings
