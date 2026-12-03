"""
retrieval_trace.py
Observability-only helper: persists the retrieval and context-selection
decisions qa.py already computes, as a JSON sidecar per question, so future
audits can inspect what actually happened instead of reconstructing it.

Writing a trace NEVER raises out to the caller -- any failure here must not
interrupt evaluation or change an answer. See write_trace().
"""
from __future__ import annotations
import json
import re
import traceback
from pathlib import Path
from typing import Any, Dict, Optional

TRACE_SCHEMA_VERSION = "1.0"

BASE_DIR = Path(__file__).resolve().parent.parent
TRACE_ROOT = BASE_DIR / "results" / "retrieval_traces"

_UNSAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9_.-]")


def safe_filename(name: str) -> str:
    """Collapse any character outside [A-Za-z0-9_.-] to '_', so a question
    id can never escape the run directory or collide with path separators."""
    if not name:
        return "unknown"
    return _UNSAFE_FILENAME_RE.sub("_", name)[:200]


def trace_path(run_id: str, question_id: str) -> Path:
    return TRACE_ROOT / safe_filename(run_id) / f"{safe_filename(question_id)}.json"


def write_trace(run_id: str, question_id: str, trace: Dict[str, Any]) -> Optional[Path]:
    """Write one question's trace dict to its own JSON sidecar file.
    Returns the path on success, or None if writing failed for any reason
    (directory creation, serialization, disk I/O, etc.) -- callers must
    treat None as "trace not written" and continue normally, never as an
    error to propagate."""
    try:
        path = trace_path(run_id, question_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(trace, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        return path
    except Exception:
        # Deliberately swallow everything: a trace-writing failure must
        # never interrupt evaluation or alter an answer. Uncomment for
        # local debugging only:
        # traceback.print_exc()
        return None
