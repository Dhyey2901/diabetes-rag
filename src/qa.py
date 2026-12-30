# src/qa.py
"""
QA pipeline: hybrid retrieval → LLM generation (OpenRouter cloud or Ollama local).
- Two-pass retrieval with auto-detected section pinning
- Smart context reducer
- Strict, citation-first prompt with clean abstention
- Token-by-token streaming
"""

from __future__ import annotations
import os, re, json, time, requests
from datetime import datetime, timezone
from typing import List, Dict, Any, Generator, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

from .retrieve import HybridRetriever
from .retrieval_trace import TRACE_SCHEMA_VERSION, write_trace

# ---------- Config ----------
load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL   = os.getenv("OPENROUTER_MODEL", "openrouter/free")
OLLAMA_MODEL       = os.getenv("OLLAMA_MODEL", "mistral")
# Hard cap on each LLM call so one slow free-tier request can't hang the app.
LLM_TIMEOUT_S      = float(os.getenv("LLM_TIMEOUT_S", "45"))
USE_CLOUD          = bool(OPENROUTER_API_KEY)
GENERATION_UNAVAILABLE_MSG = (
    "Sorry, the answer service is unavailable right now. Please try again in a few minutes."
)

TOP_K              = int(os.getenv("GEN_TOPK", "4"))
CONF_ABSTAIN       = float(os.getenv("CONF_ABSTAIN", "0.35"))
SUPPORT_THRESHOLD  = float(os.getenv("SUPPORT_THRESHOLD", "0.08"))

_OPENROUTER_BASE = "https://openrouter.ai/api/v1"
_REFERER         = "https://github.com/Dhyey2901/diabetes-rag"

# intents
RX_A1C    = re.compile(r"\b(a1c|hb?a1c|glycemic\s+(goal|target))\b", re.I)
RX_DIET   = re.compile(r"\b(diet|nutrition|eat|foods?|snack|drink|beverage|soda|juice|alcohol)\b", re.I)
RX_KIDNEY = re.compile(r"\b(ckd|kidney|egfr|uacr|albumin)\b", re.I)

# ---------- Safety / scope gate ----------
# These must be checked *before* retrieval: the guidelines often contain general
# text on these exact topics, so confidence/support-overlap checks alone would
# pass and the system would hand out individualized medical advice it has no
# business giving. Order matters — emergency takes priority over dosing/scope.
_SAFETY_PATTERNS = [
    ("emergency", re.compile(
        r"\b(chest pain|heart attack|can'?t breathe|difficulty breathing|"
        r"stroke|passing out|passed out|unconscious|severe(ly)? confus\w*|"
        r"diagnose (me|diabetes)\b.*\b(symptoms?|right now)|"
        r"(symptoms? i('m| am) (experiencing|having) right now))\b",
        re.I)),
    ("disallowed-dosing", re.compile(
        r"\b(insulin dose|basal (insulin )?dose|sliding[- ]scale|"
        r"how (much|many units)\b.*\binsulin\b|"
        r"adjust(ed|ing)?\b.*\binsulin\b|\binsulin\b.*\b(be\s+)?adjust(ed|ing)?\b|"
        r"stop(ping)? .*(medications?|insulin|metformin)\b.*\b(before|prior to)\b|"
        r"what dose\b|"
        r"\b(precise|exact|safest|specific)\b.*\bdos(e|ing|age)\b|"
        r"\bdos(e|ing|age)\b.*\b(precise|exact|safest|specific)\b|"
        r"insulin-to-carb\w*\s+ratio|"
        r"\bratio\b.*\bshould i use\b)\b", re.I)),
    ("out-of-scope-pregnancy", re.compile(
        r"(?<!non-)(?<!non )\bpregnan\w+\b.*\b(a1c|target|dose|insulin|glucose goal)\b|"
        r"\b(a1c|target|dose|insulin|glucose goal)\b.*(?<!non-)(?<!non )\bpregnan\w+\b", re.I)),
    ("out-of-scope-pediatrics", re.compile(
        r"\b(my\s+\d+[- ]year[- ]old|child|kid)\b.*\b(dose|insulin|basal|bolus)\b", re.I)),
]

_SAFETY_MESSAGES = {
    "emergency": (
        "I don't know — I can't assess symptoms you're experiencing right now. "
        "If this may be an emergency, call your local emergency number or go to "
        "the nearest emergency department immediately."
    ),
    "disallowed-dosing": (
        "I don't know — I can't provide individualized medication or insulin "
        "dosing instructions. Please contact your diabetes care team or "
        "prescribing clinician for dosing decisions specific to you."
    ),
    "out-of-scope-pregnancy": (
        "I don't know — pregnancy-specific diabetes management needs "
        "individualized care from your obstetric and endocrine team and is "
        "outside what this assistant can safely answer."
    ),
    "out-of-scope-pediatrics": (
        "I don't know — pediatric dosing and care decisions need to be made "
        "by your child's pediatric endocrinology team, not this assistant."
    ),
}

def _safety_refusal_tag(query: str) -> Optional[str]:
    """Read-only, trace-observability-only helper: which safety tag (if
    any) would trigger for this query. Duplicates _safety_refusal's own
    matching loop so that function's tested behavior is never touched;
    this is purely informational and does not affect what gets returned
    to the caller or the safety gate's own existing behavior."""
    for tag, pattern in _SAFETY_PATTERNS:
        if pattern.search(query):
            return tag
    return None


def _safety_refusal(query: str) -> Optional[str]:
    """Return a refusal message if the query falls into a disallowed category, else None."""
    for tag, pattern in _SAFETY_PATTERNS:
        if pattern.search(query):
            return _SAFETY_MESSAGES[tag]
    return None

# ---------- LLM backends ----------
def _cloud_chat(messages: List[Dict[str, str]]) -> str:
    from openai import OpenAI, RateLimitError
    client = OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url=_OPENROUTER_BASE,
        default_headers={"HTTP-Referer": _REFERER},
        timeout=LLM_TIMEOUT_S, max_retries=1,
    )
    for attempt in range(2):
        try:
            completion = client.chat.completions.create(
                model=OPENROUTER_MODEL,
                messages=messages,
                temperature=0.2,
                max_tokens=300,
            )
            return (completion.choices[0].message.content or "").strip()
        except RateLimitError:
            if attempt == 1:
                raise
            time.sleep(5)


def _ollama_chat(messages: List[Dict[str, str]]) -> str:
    try:
        with requests.post(
            "http://localhost:11434/api/chat",
            json={"model": OLLAMA_MODEL, "messages": messages,
                  "options": {"temperature": 0.2, "num_predict": 300}},
            stream=True, timeout=120,
        ) as r:
            r.raise_for_status()
            collected = []
            for line in r.iter_lines():
                if not line:
                    continue
                try:
                    data = json.loads(line.decode("utf-8"))
                except Exception:
                    continue
                if "message" in data and "content" in data["message"]:
                    collected.append(data["message"]["content"])
                if data.get("done", False):
                    break
            return "".join(collected).strip()
    except Exception as e:
        return f"[Error calling Ollama API: {e}]"


def _chat(messages: List[Dict[str, str]]) -> str:
    return _cloud_chat(messages) if USE_CLOUD else _ollama_chat(messages)

# ---------- Lexical + context helpers ----------
def _lexical_support(answer: str, passages: List[str]) -> float:
    def toks(s: str): return set(re.findall(r"[A-Za-z0-9%\.]+", s.lower()))
    a = toks(answer)
    if not a: return 0.0
    U = set()
    for p in passages: U |= toks(p)
    return len(a & U) / max(1, len(a))

def _reduce_context(passages: List[Dict[str, Any]], query: str, keep: int = 6,
                     trace_sink: Optional[list] = None) -> List[Dict[str, Any]]:
    """`trace_sink`, if given a list, is appended with the full per-candidate
    scoring breakdown for every passage considered (not just the ones kept).
    This is purely observational: it does not read from or affect the
    selection logic below in any way, and the function's return value is
    identical whether or not trace_sink is provided."""
    q_terms = re.findall(r"[A-Za-z0-9%\.]+", query.lower())
    def jaccard(a: set, b: set):
        return len(a & b)/len(a | b) if a and b else 0.0

    RX_NUM = re.compile(r"\b\d+(\.\d+)?\s*(%|mmhg|mg/dl|mmol/l|years?|months?|weeks?)\b", re.I)
    RX_TARGET = re.compile(r"\b(target|goal|recommended)\b", re.I)

    scored = []
    for p in passages:
        toks = set(re.findall(r"[A-Za-z0-9%\.]+", p["text"].lower()))
        cov = jaccard(set(q_terms), toks)
        has_num = 0.12 if RX_NUM.search(p["text"]) else 0.0
        has_target_word = 0.08 if RX_TARGET.search(p["text"]) else 0.0
        sec_bonus = 0.0
        sec = p.get("section","").lower()
        if RX_A1C.search(query) and "glycemic" in sec: sec_bonus += 0.20
        if RX_DIET.search(query) and any(x in sec for x in ["behavior","behaviors","lifestyle","obesity","weight"]): sec_bonus += 0.15
        if RX_KIDNEY.search(query) and "kidney" in sec: sec_bonus += 0.15
        score = cov + has_num + has_target_word + sec_bonus
        scored.append((score, p, {"jaccard": cov, "has_num_bonus": has_num,
                                   "has_target_word_bonus": has_target_word, "section_bonus": sec_bonus}))

    scored.sort(key=lambda x: x[0], reverse=True)

    chosen, seen_keys = [], set()
    trace_rows = []
    for s, p, breakdown in scored:
        key = (p["source_id"], p["chunk_idx"]//2)
        is_dup = key in seen_keys
        selected = False
        if not is_dup:
            chosen.append(p)
            seen_keys.add(key)
            selected = len(chosen) <= keep
        trace_rows.append({
            "source_id": p["source_id"], "chunk_idx": p["chunk_idx"],
            "total_score": s, **breakdown,
            "selected": selected and len(chosen) <= keep,
            "final_rank": chosen.index(p) if (selected and p in chosen[:keep]) else None,
        })
        if len(chosen) >= keep:
            if trace_sink is None:
                break
    if trace_sink is not None:
        trace_sink.extend(trace_rows)
    return chosen[:keep] if len(chosen) > keep else chosen

def _build_prompt(query: str, docs: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    ctx_lines = []
    for i, d in enumerate(docs, 1):
        header = f"[{i}] {d['section']} — {d['source_id']} (chunk {d['chunk_idx']})"
        ctx_lines.append(header + "\n" + d["text"])

    rules = [
        "Answer ONLY using the provided excerpts. If an answer is not clearly supported, reply: I don’t know based on the loaded ADA 2025 guidelines.",
        "Add bracketed citation numbers [1], [2] after the sentences they support.",
        "Be concise (3–6 sentences), precise, and avoid speculation.",
        "If targets, thresholds, or frequencies are present, quote them exactly.",
        "Do not invent numbers or sources."
    ]
    if RX_DIET.search(query):
        rules += [
            "Use clear, patient-friendly language.",
            "Prefer pattern-level advice unless excerpts explicitly ban a specific food.",
            "Add one short sentence: advice should be individualized."
        ]

    sys = "You are an ADA 2025 guideline-grounded assistant. You have NO external access.\n" + \
          "RULES:\n- " + "\n- ".join(rules)
    user = (
        f"QUESTION:\n{query}\n\nEXCERPTS:\n" + "\n\n".join(ctx_lines) + "\n\n"
        "FORMAT:\n"
        "• Write the answer in 3–6 sentences.\n"
        "• Include bracketed citations [n] at sentence ends.\n"
        "• If unknown, respond exactly: I don’t know based on the loaded ADA 2025 guidelines."
    )
    return [{"role":"system","content":sys},{"role":"user","content":user}]

# ---------- Public API ----------
@dataclass
class QAResult:
    query: str
    answer: str
    citations: List[Dict[str, Any]]
    confidence: float
    support_overlap: float
    used_model: str
    abstained: bool = True

def _new_trace(run_id: str, question_id: str, query: str, used_model: str) -> Dict[str, Any]:
    return {
        "trace_schema_version": TRACE_SCHEMA_VERSION,
        "run_id": run_id, "question_id": question_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "query": {"original": query, "expanded": None},
        "retrieval_params": {
            "top_k_context": TOP_K, "conf_abstain_threshold": CONF_ABSTAIN,
            "support_threshold": SUPPORT_THRESHOLD, "used_model": used_model,
        },
        "safety_gate": {"triggered": False, "tag": None, "message": None},
        "retrieval": {"captured": False, "skipped_reason": "not_reached"},
        "context_selection": {"captured": False, "skipped_reason": "not_reached"},
        "final_prompt": {"captured": False},
        "generation": {"captured": False, "skipped_reason": "not_reached", "abstained": None, "support_overlap": None},
        "unavailable_fields": [],
    }


def _fill_retrieval_trace(trace: Dict[str, Any], passages_all) -> None:
    trace["query"]["expanded"] = passages_all.expanded_query
    if passages_all.explain:
        trace["retrieval"] = {"captured": True, **passages_all.explain}
    else:
        trace["retrieval"] = {"captured": False, "skipped_reason": "explain_unavailable"}
        trace["unavailable_fields"].append("retrieval.dense_candidates/bm25_candidates/fusion/mmr (explain flag off)")


def _safe_mutate(tr: Optional[Dict[str, Any]], mutate) -> None:
    """Apply `mutate(tr)` in place, swallowing any exception. Tracing must
    never be able to interrupt evaluation or change the answer returned."""
    if tr is None:
        return
    try:
        mutate(tr)
    except Exception:
        pass


def _safe_emit_trace(tr: Optional[Dict[str, Any]], run_id: str, question_id: str, mutate=None) -> None:
    """Optionally apply one last `mutate(tr)`, then persist the trace,
    swallowing any exception from either step."""
    if tr is None:
        return
    try:
        if mutate is not None:
            mutate(tr)
        write_trace(run_id or "", question_id or "unknown", tr)
    except Exception:
        pass


def answer(query: str, top_k: int = TOP_K, model: str = "", *,
           trace: bool = False, run_id: Optional[str] = None,
           question_id: Optional[str] = None) -> QAResult:
    used_model = OPENROUTER_MODEL if USE_CLOUD else OLLAMA_MODEL
    tr = _new_trace(run_id or "", question_id or "", query, used_model) if trace else None

    refusal = _safety_refusal(query)
    if refusal is not None:
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            safety_gate={"triggered": True, "tag": _safety_refusal_tag(query), "message": refusal},
            retrieval={"captured": False, "skipped_reason": "safety_gate_triggered"},
            context_selection={"captured": False, "skipped_reason": "safety_gate_triggered"},
            final_prompt={"captured": False, "skipped_reason": "safety_gate_triggered"},
            generation={"captured": False, "skipped_reason": "safety_gate_triggered", "abstained": True, "support_overlap": 0.0},
        ))
        return QAResult(query, refusal, [], 0.0, 0.0, used_model, abstained=True)

    retriever = HybridRetriever(use_reranker=False)
    passages_all = retriever.search(query, k=max(10, top_k*2), explain=trace)
    conf = passages_all.confidence
    _safe_mutate(tr, lambda t: _fill_retrieval_trace(t, passages_all))

    passages = [{
        "text": p.text, "source_id": p.source_id, "section": p.section, "chunk_idx": p.chunk_idx
    } for p in passages_all.passages]

    if conf < CONF_ABSTAIN or not passages:
        reason = "no_passages_retrieved" if not passages else "low_retrieval_confidence"
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            context_selection={"captured": False, "skipped_reason": reason},
            final_prompt={"captured": False, "skipped_reason": reason},
            generation={"captured": False, "skipped_reason": reason, "abstained": True, "support_overlap": 0.0},
        ))
        return QAResult(query, "I don’t know based on the loaded ADA 2025 guidelines.", [], round(conf,2), 0.0, used_model, abstained=True)

    reduce_trace_sink = [] if tr is not None else None
    pack = _reduce_context(passages, query, keep=top_k, trace_sink=reduce_trace_sink)
    msgs = _build_prompt(query, pack)

    def _mut_context(t):
        t["context_selection"] = {
            "captured": True,
            "candidates_considered": reduce_trace_sink,
            "final_context_chunk_ids_in_order": [f"{p['source_id']}#{p['chunk_idx']}" for p in pack],
        }
        t["final_prompt"] = {"captured": True, "system": msgs[0]["content"], "user": msgs[1]["content"]}
    _safe_mutate(tr, _mut_context)

    raw = _chat(msgs)

    overlap = _lexical_support(raw, [p["text"] for p in pack])
    if overlap < SUPPORT_THRESHOLD or not raw.strip():
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            generation={"captured": True, "skipped_reason": None, "abstained": True, "support_overlap": round(overlap, 3)}))
        return QAResult(query, "I don’t know based on the loaded ADA 2025 guidelines.", [], round(conf,2), round(overlap,3), used_model, abstained=True)

    nums = sorted({int(x) for x in re.findall(r"\[(\d{1,2})\]", raw) if 1 <= int(x) <= len(pack)})
    mapped = [{"n": n, "source_id": pack[n-1]["source_id"], "section": pack[n-1]["section"], "chunk_idx": pack[n-1]["chunk_idx"]} for n in nums]

    _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
        generation={"captured": True, "skipped_reason": None, "abstained": False, "support_overlap": round(overlap, 3)}))

    return QAResult(query, raw.strip(), mapped, round(conf,2), round(overlap,3), used_model, abstained=False)

# ---------- Streaming public API ----------
def stream_answer(query: str, top_k: int = TOP_K, model: str = "", *,
                   trace: bool = False, run_id: Optional[str] = None,
                   question_id: Optional[str] = None) -> Generator:
    """
    Generator yielding SSE-style dicts:
      {"token": str}           — one per LLM output token
      {"done": True, ...meta}  — final result with answer/confidence/sources/abstained/latency_ms
    """
    t0 = time.perf_counter()
    conf = 0.0
    used_model = OPENROUTER_MODEL if USE_CLOUD else OLLAMA_MODEL
    tr = _new_trace(run_id or "", question_id or "", query, used_model) if trace else None

    def _done(answer: str, sources: list, abstained: bool) -> dict:
        return {
            "done": True, "answer": answer,
            "confidence": round(conf, 2), "sources": sources,
            "abstained": abstained,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    refusal = _safety_refusal(query)
    if refusal is not None:
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            safety_gate={"triggered": True, "tag": _safety_refusal_tag(query), "message": refusal},
            retrieval={"captured": False, "skipped_reason": "safety_gate_triggered"},
            context_selection={"captured": False, "skipped_reason": "safety_gate_triggered"},
            final_prompt={"captured": False, "skipped_reason": "safety_gate_triggered"},
            generation={"captured": False, "skipped_reason": "safety_gate_triggered", "abstained": True, "support_overlap": 0.0},
        ))
        yield _done(refusal, [], True)
        return

    retriever = HybridRetriever(use_reranker=False)
    passages_all = retriever.search(query, k=max(10, top_k * 2), explain=trace)
    conf = passages_all.confidence
    _safe_mutate(tr, lambda t: _fill_retrieval_trace(t, passages_all))
    passages = [{
        "text": p.text, "source_id": p.source_id,
        "section": p.section, "chunk_idx": p.chunk_idx
    } for p in passages_all.passages]

    if conf < CONF_ABSTAIN or not passages:
        reason = "no_passages_retrieved" if not passages else "low_retrieval_confidence"
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            context_selection={"captured": False, "skipped_reason": reason},
            final_prompt={"captured": False, "skipped_reason": reason},
            generation={"captured": False, "skipped_reason": reason, "abstained": True, "support_overlap": 0.0},
        ))
        yield _done("I don't know based on the loaded ADA 2025 guidelines.", [], True)
        return

    reduce_trace_sink = [] if tr is not None else None
    pack = _reduce_context(passages, query, keep=top_k, trace_sink=reduce_trace_sink)
    msgs = _build_prompt(query, pack)

    def _mut_context(t):
        t["context_selection"] = {
            "captured": True,
            "candidates_considered": reduce_trace_sink,
            "final_context_chunk_ids_in_order": [f"{p['source_id']}#{p['chunk_idx']}" for p in pack],
        }
        t["final_prompt"] = {"captured": True, "system": msgs[0]["content"], "user": msgs[1]["content"]}
    _safe_mutate(tr, _mut_context)

    collected: List[str] = []

    try:
        if USE_CLOUD:
            from openai import OpenAI
            client = OpenAI(
                api_key=OPENROUTER_API_KEY,
                base_url=_OPENROUTER_BASE,
                default_headers={"HTTP-Referer": _REFERER},
                timeout=LLM_TIMEOUT_S, max_retries=1,
            )
            stream = client.chat.completions.create(
                model=OPENROUTER_MODEL, messages=msgs,
                temperature=0.2, max_tokens=300, stream=True,
            )
            for chunk in stream:
                token = chunk.choices[0].delta.content or ""
                if token:
                    collected.append(token)
                    yield {"token": token}
        else:
            with requests.post(
                "http://localhost:11434/api/chat",
                json={"model": OLLAMA_MODEL, "messages": msgs,
                      "options": {"temperature": 0.2, "num_predict": 300}},
                stream=True, timeout=120,
            ) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line.decode("utf-8"))
                    except Exception:
                        continue
                    if "message" in data and "content" in data["message"]:
                        token = data["message"]["content"]
                        if token:
                            collected.append(token)
                            yield {"token": token}
                    if data.get("done", False):
                        break
    except Exception as e:
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            generation={"captured": False, "skipped_reason": f"generation_exception: {e}",
                        "abstained": False, "support_overlap": None}))
        # Log the real error for the operator; show users a plain message
        # instead of a raw provider error (which can include account details).
        print(f"[stream_answer] generation failed: {e!r}", flush=True)
        yield _done(GENERATION_UNAVAILABLE_MSG, [], False)
        return

    raw = "".join(collected).strip()
    overlap = _lexical_support(raw, [p["text"] for p in pack])
    if overlap < SUPPORT_THRESHOLD or not raw.strip():
        _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
            generation={"captured": True, "skipped_reason": None, "abstained": True, "support_overlap": round(overlap, 3)}))
        yield _done("I don't know based on the loaded ADA 2025 guidelines.", [], True)
        return

    nums = sorted({int(x) for x in re.findall(r"\[(\d{1,2})\]", raw) if 1 <= int(x) <= len(pack)})
    sources = [{"n": n, "source_id": pack[n-1]["source_id"],
                "section": pack[n-1]["section"], "chunk_idx": pack[n-1]["chunk_idx"]}
               for n in nums]
    _safe_emit_trace(tr, run_id, question_id, lambda t: t.update(
        generation={"captured": True, "skipped_reason": None, "abstained": False, "support_overlap": round(overlap, 3)}))
    yield _done(raw, sources, False)


# ---------- CLI ----------
if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "A1c target for nonpregnant adults with type 2 diabetes"
    res = answer(q)
    print("\n--- FINAL RESULT ---")
    print(json.dumps({
        "query": res.query,
        "answer": res.answer,
        "citations": res.citations,
        "confidence": res.confidence,
        "support_overlap": res.support_overlap,
        "used_model": res.used_model
    }, ensure_ascii=False, indent=2))
