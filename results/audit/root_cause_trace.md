# Root-Cause Trace: Retrieval → Generation (read-only)

**Methodology.** No LLM calls were made, no source code or indexes were modified, no evaluation labels were changed. Questions, gold answers, and saved model answers are read directly from existing files (`data/eval/gold_diabetes_80.json`, `results/evaluation_results.json`) — **historical**. Dense ranking, BM25 ranking, fusion ranking, MMR selection, and the final context were **never saved** by any prior evaluation run; they are **reconstructed** by replaying `src/retrieve.py`'s and `src/qa.py`'s existing, unmodified, deterministic code against the production index, which is verified unchanged since the eval run that produced `evaluation_results.json` (index files modified 2025-12-02 17:27–17:28; results file modified 18:33, afterward). Every reconstructed field is labeled as such in `root_cause_trace.json`. One case (q027) is reported as a **confirmed reconstruction failure**, not papered over.

## Root-cause distribution (13 cases)

| Category | Count |
|---|---|
| RETRIEVAL_FAILURE | 6 |
| GENERATION_FAILURE | 3 |
| SOURCE_OR_GOLD_MISMATCH | 2 |
| INDETERMINATE | 1 |
| CONTEXT_SELECTION_FAILURE (as sole primary cause) | 0 |

## Case-by-case summary

| Case | Root cause | Confidence | One-line evidence |
|---|---|---|---|
| s028 | RETRIEVAL_FAILURE | HIGH | Rec 10.35 (aspirin recommended for secondary prevention) never entered any candidate pool; context was dominated by primary-prevention bleeding-risk trial data |
| q006 / s006 | RETRIEVAL_FAILURE | MEDIUM-HIGH | The risk-to-statin-intensity mapping text (recs 10.19/10.21/10.22) was absent from context; only the drug-dosing table was retrieved |
| q007 | GENERATION_FAILURE | MEDIUM | A specific, wrong hepatitis B age threshold was stated with zero supporting text anywhere in reconstructed context — looks like fabrication, though absent grounding is a contributing factor |
| q008 / s008 | RETRIEVAL_FAILURE | HIGH | **Verbatim match**: a pediatric-chapter recommendation (14.48) was retrieved and quoted almost word-for-word for an adult-framed question |
| q024 / s024 | RETRIEVAL_FAILURE | HIGH | **Verbatim match**: same cross-population contamination, different chapter/topic (youth distress-screening text answering an adult depression-screening question) |
| q027 | INDETERMINATE | LOW (causal chain) | Saved answer closely matches the same youth-distress chunk identified in q024/s024, but deterministic replay against the verified-unchanged index does not retrieve it for this query — a confirmed, unresolved reconstruction gap |
| s012 | GENERATION_FAILURE | MEDIUM | Context explicitly named "established kidney disease" as a qualifying condition; the answer discussed only ASCVD, never engaging the CKD framing asked about |
| s017 | GENERATION_FAILURE | HIGH | **Verbatim match, strongest finding in this audit**: the exact self-care facts (daily inspection, avoid barefoot walking) were present in the one chunk actually supplied to the model, which answered about specialist referral instead |
| q005 / s005 | SOURCE_OR_GOLD_MISMATCH | HIGH | The loaded 2025 ADA source states a single <130/80 mmHg goal (rec 10.4); gold's <140/90 framing doesn't match this corpus. The model's answer is arguably *more* correct than gold here. |

## Repeated patterns

1. **Cross-population retrieval contamination** — the single largest pattern, confirmed via verbatim text matches in 4 of 5 related cases (q008, s008, q024, s024, and very likely q027). A pediatric/youth-chapter chunk answering a structurally similar question gets retrieved for an adult-framed query. This is a systemic weakness in how dense/BM25 scoring distinguishes population, not isolated incidents.
2. **Correct evidence present but unused by generation** — s017 (confirmed HIGH confidence), with s012 and q024/s024 showing the correct chunk coexisting with the wrong one in the same final context. The local model (gemma:2b) does not reliably extract the relevant sentence from a longer, multi-topic chunk.
3. **Confident generation without grounding** — q007's specific wrong number had no supporting text anywhere in context, suggesting `_lexical_support`'s overlap check is too weak to catch ungrounded specific claims.

## Missing observability that prevents confident diagnosis

- No per-question retrieval/context trace is ever saved by `evaluate_gold.py` or `qa.py`. Every retrieval-side finding here required reconstruction, which is only valid because the index happens to be unchanged — a fragile, non-repeatable assumption.
- **q027 is a direct, confirmed demonstration of reconstruction failure**: deterministic replay against the verified-unchanged index does not reproduce content the saved answer's text strongly implies was in its original context. Without a saved trace, this is permanently unresolvable, not just inconvenient.
- `QAResult` doesn't record which candidates were considered and rejected by `_reduce_context` — only the final 4 and their citations. Even future saved traces would need new instrumentation there, not just a log of the final answer.

## Smallest recommended next experiment

Add a single, non-invasive logging hook to `qa.answer()` (and `stream_answer()`) that writes the full retrieval trace — dense top-k ids+scores, BM25 top-k ids+scores, fused candidate ids, MMR-selected ids, and the `_reduce_context` scoring breakdown — to a per-question JSON sidecar file whenever `evaluate_gold.py` calls it. This changes no retrieval or generation behavior, needs no threshold tuning, and carries no production risk — it only persists data that already exists transiently in memory during each call. Running the next full evaluation with this logging in place would let every future audit read a real saved trace instead of reconstructing one, closing exactly the gap that made q027 unresolvable here.
