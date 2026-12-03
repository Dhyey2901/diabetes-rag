"""
generate_clinical_audit_report.py
Runs the experimental clinical_correctness_audit over the saved, existing
results/evaluation_results.json (read-only -- this file is never modified)
and writes a SEPARATE report (JSON + Markdown) under results/audit/.

This does not call the LLM, does not touch retrieval/chunking/QA/safety
gate code, and does not modify evaluate_gold.py, evaluate_gold_v2.py, or
evaluate_gold.py's output file. It is purely a read-and-report tool.

Run: python -m src.generate_clinical_audit_report
"""
import json
from pathlib import Path

from src.evaluate_gold_v2 import rescore_answerable_results
from src.clinical_correctness_audit import audit_results, PASS, FLAG, INSUFFICIENT

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_PATH = BASE_DIR / "results/evaluation_results.json"
OUT_DIR = BASE_DIR / "results/audit"


def main():
    old_results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))

    # Audit the CORRECT population as determined by the refusal-aware
    # evaluator (evaluate_gold_v2), not the raw/original CORRECT labels --
    # per "preserve the refusal-aware evaluator."
    refusal_corrected = rescore_answerable_results(old_results)
    findings = audit_results(refusal_corrected["detailed_results"])

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    json_out = {
        "source_results_file": str(RESULTS_PATH),
        "audited_population": "answerable, CORRECT-labeled (post refusal-aware rescoring)",
        "total_audited": len(findings),
        "summary": {
            "overall_PASS": sum(1 for f in findings if f.overall_status == PASS),
            "overall_FLAG_FOR_REVIEW": sum(1 for f in findings if f.overall_status == FLAG),
            "overall_INSUFFICIENT_EVIDENCE": sum(1 for f in findings if f.overall_status == INSUFFICIENT),
        },
        "findings": [f.to_dict() for f in findings],
    }
    (OUT_DIR / "clinical_correctness_audit.json").write_text(
        json.dumps(json_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    md_lines = [
        "# Clinical Correctness Audit (experimental, read-only)",
        "",
        f"Audited {len(findings)} answerable, CORRECT-labeled answers "
        "(after refusal-aware rescoring) against `data/clean/*.md` source text.",
        "",
        f"- PASS: {json_out['summary']['overall_PASS']}",
        f"- FLAG_FOR_REVIEW: {json_out['summary']['overall_FLAG_FOR_REVIEW']}",
        f"- INSUFFICIENT_EVIDENCE: {json_out['summary']['overall_INSUFFICIENT_EVIDENCE']}",
        "",
        "## Flagged / insufficient-evidence findings",
        "",
    ]
    for f in findings:
        if f.overall_status == PASS:
            continue
        md_lines += [
            f"### {f.question_id} [{f.category}] -- {f.overall_status}",
            f"**Question:** {f.question}",
            f"**Answer:** {f.answer}",
            f"**Gold:** {f.gold_answer}",
            f"- Population consistency: `{f.population_consistency.status}` -- {f.population_consistency.reason}",
            f"- Recommendation polarity: `{f.recommendation_polarity.status}` -- {f.recommendation_polarity.reason}",
            f"- Clinical parameter consistency: `{f.clinical_parameter_consistency.status}` -- {f.clinical_parameter_consistency.reason}",
            "",
        ]
    (OUT_DIR / "clinical_correctness_audit.md").write_text("\n".join(md_lines), encoding="utf-8")

    print(f"Audited {len(findings)} CORRECT answers.")
    print(json.dumps(json_out["summary"], indent=2))
    print(f"\nWrote {OUT_DIR / 'clinical_correctness_audit.json'}")
    print(f"Wrote {OUT_DIR / 'clinical_correctness_audit.md'}")


if __name__ == "__main__":
    main()
