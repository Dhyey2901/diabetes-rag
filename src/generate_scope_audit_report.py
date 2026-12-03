"""
generate_scope_audit_report.py
Runs the experimental scope_audit over the saved, existing
results/evaluation_results.json (read-only) and writes a SEPARATE report
under results/audit/. Does not modify any saved results or evaluator.

Run: python -m src.generate_scope_audit_report
"""
import json
from pathlib import Path

from src.evaluate_gold_v2 import rescore_answerable_results
from src.scope_audit import audit_results, ADDRESSES, PARTIAL, MISMATCH, INSUFFICIENT

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_PATH = BASE_DIR / "results/evaluation_results.json"
OUT_DIR = BASE_DIR / "results/audit"


def main():
    old_results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    refusal_corrected = rescore_answerable_results(old_results)
    findings = audit_results(refusal_corrected["detailed_results"])

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    counts = {
        "ADDRESSES_QUESTION": sum(1 for f in findings if f.status == ADDRESSES),
        "PARTIALLY_ADDRESSES_QUESTION": sum(1 for f in findings if f.status == PARTIAL),
        "TOPIC_MISMATCH": sum(1 for f in findings if f.status == MISMATCH),
        "INSUFFICIENT_EVIDENCE": sum(1 for f in findings if f.status == INSUFFICIENT),
    }

    json_out = {
        "source_results_file": str(RESULTS_PATH),
        "audited_population": "answerable, CORRECT-labeled (post refusal-aware rescoring)",
        "total_audited": len(findings),
        "summary": counts,
        "findings": [f.to_dict() for f in findings],
    }
    (OUT_DIR / "scope_audit.json").write_text(
        json.dumps(json_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    md_lines = [
        "# Question-Answer Scope Audit (experimental, read-only)",
        "",
        f"Audited {len(findings)} answerable, CORRECT-labeled answers "
        "(after refusal-aware rescoring).",
        "",
        f"- ADDRESSES_QUESTION: {counts['ADDRESSES_QUESTION']}",
        f"- PARTIALLY_ADDRESSES_QUESTION: {counts['PARTIALLY_ADDRESSES_QUESTION']}",
        f"- TOPIC_MISMATCH: {counts['TOPIC_MISMATCH']}",
        f"- INSUFFICIENT_EVIDENCE: {counts['INSUFFICIENT_EVIDENCE']}",
        "",
        "## Non-ADDRESSES_QUESTION findings",
        "",
    ]
    for f in findings:
        if f.status == ADDRESSES:
            continue
        md_lines += [
            f"### {f.question_id} [{f.category}] -- {f.status}",
            f"**Question:** {f.question}",
            f"**Answer:** {f.answer}",
            f"**Gold:** {f.gold_answer}",
            f"- Main topic: {f.main_topic}",
            f"- Requested action: {f.requested_action}",
            f"- Target population: {f.target_population}",
            f"- Requested indication: {f.requested_indication}",
            f"- What the answer actually addresses: {f.answer_addresses}",
            f"- Reason: {f.reason}",
            f"- Evidence: {f.evidence_ref or 'n/a'}",
            "",
        ]
    (OUT_DIR / "scope_audit.md").write_text("\n".join(md_lines), encoding="utf-8")

    print(f"Audited {len(findings)} CORRECT answers.")
    print(json.dumps(counts, indent=2))
    print(f"\nWrote {OUT_DIR / 'scope_audit.json'}")
    print(f"Wrote {OUT_DIR / 'scope_audit.md'}")


if __name__ == "__main__":
    main()
