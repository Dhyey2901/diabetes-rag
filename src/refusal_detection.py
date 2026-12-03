"""
Explicit-refusal detection for evaluator scoring.

Root cause this addresses: evaluate_gold.py's `_evaluate_answerable()` scores
any non-abstained answer purely by keyword/number overlap with the gold
answer (`_calculate_answer_relevance`). It never checks whether the answer
text is itself a refusal ("the passage does not provide information... so I
cannot answer"). Because such refusal sentences echo back entities from the
question (which also appear in the gold answer), they frequently clear the
0.3 relevance threshold and get scored CORRECT despite answering nothing.

This module provides `is_explicit_refusal()`, used by evaluate_gold_v2.py to
veto that CORRECT classification -- and ONLY that one failure mode. It is
intentionally conservative: a refusal signal must dominate the answer (by
character share) to trigger, so a substantive multi-sentence answer that
contains one hedging/limitation sentence is left alone.
"""
import re
from typing import List

_APOS = "['’]"

_GREETING_RE = re.compile(
    r"^\s*(sure,?\s*)?here" + _APOS + r"?s?\s+(is\s+)?the\s+answer:?\s*", re.I
)

# Signal A: a clause denying the context/guidelines contain the requested info.
_LACKS_INFO_RE = re.compile(
    r"\b(the\s+)?(passage|excerpts?|context|guidelines?|provided\s+context|ada\s+2025\s+guidelines?)\b"
    r"[^.?!]{0,100}?"
    r"\b(does|do)\s*n" + _APOS + r"?o?t\s+(provide|specify|contain|address|mention|offer|include)\b",
    re.I | re.S,
)

# Signal B: an explicit statement of inability to answer the question.
_CANT_ANSWER_RE = re.compile(
    r"\b(cannot|can" + _APOS + r"?t|unable to)\s+answer\b", re.I
)

# The exact canned abstention string qa.py itself emits (src/qa.py's
# _SAFETY_MESSAGES / fallback "I don't know..." text) -- if this literal
# phrase leaks into a nominally non-abstained answer, it is unconditionally
# a non-answer regardless of where it sits or how long the rest of the text is.
_STRONG_ABSTENTION_RE = re.compile(
    r"\bi\s+don" + _APOS + r"?t\s+know\b[^.?!]{0,80}\b(guidelines?|context|passage|excerpts?)\b",
    re.I | re.S,
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")

# A refusal signal must account for at least this share of the answer's
# non-greeting character length to count as an explicit refusal. Below this,
# it's treated as a caveat inside an otherwise substantive answer.
DOMINANCE_THRESHOLD = 0.5


def _strip_greeting(answer: str) -> str:
    return _GREETING_RE.sub("", answer.strip()).strip()


def _split_sentences(text: str) -> List[str]:
    return [s for s in _SENTENCE_SPLIT_RE.split(text) if s.strip()]


def is_explicit_refusal(answer: str) -> bool:
    """True if `answer` is dominated by an explicit non-answer/refusal
    signal -- i.e. a statement that the supplied context lacks the
    requested information, and/or an explicit "cannot answer" statement.
    Conservative by design: either signal buried in an otherwise
    substantive multi-sentence answer does NOT trigger this, unless it's
    the system's own literal canned abstention phrase, which always does."""
    if not answer or not answer.strip():
        return True  # an empty answer is, functionally, a non-answer

    stripped = _strip_greeting(answer)
    if not stripped:
        return True

    if _STRONG_ABSTENTION_RE.search(stripped):
        return True

    sentences = _split_sentences(stripped)
    if not sentences:
        sentences = [stripped]

    total_chars = sum(len(s) for s in sentences)
    if total_chars == 0:
        return True

    refusal_chars = sum(
        len(s) for s in sentences
        if _LACKS_INFO_RE.search(s) or _CANT_ANSWER_RE.search(s)
    )
    if refusal_chars == 0:
        return False

    return (refusal_chars / total_chars) >= DOMINANCE_THRESHOLD
