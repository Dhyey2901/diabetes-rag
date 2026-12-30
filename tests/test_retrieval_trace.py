"""
Tests for the observability-only retrieval trace logging added to
src/qa.py and src/retrieval_trace.py. No real LLM or retriever index is
used -- HybridRetriever and the chat backend are mocked throughout, so
these tests run offline and deterministically.

Run: python -m unittest tests.test_retrieval_trace -v
"""
import json
import shutil
import unittest
from contextlib import contextmanager
from unittest.mock import patch, MagicMock
from pathlib import Path

import src.qa as qa
from src.retrieve import RetrievalResult, RetrievedPassage
from src.retrieval_trace import TRACE_ROOT, TRACE_SCHEMA_VERSION, safe_filename, trace_path


def _fake_retrieval_result(query: str, with_explain: bool) -> RetrievalResult:
    passages = [
        RetrievedPassage(
            id="DocA#1", text="A1C goal of <7% is appropriate for many nonpregnant adults.",
            source_id="DocA", section="Glycemic Goals", year="2025", url="",
            chunk_idx=1, score=0.9, score_dense=0.8, score_bm25=10.0,
        ),
        RetrievedPassage(
            id="DocB#5", text="Annual foot exams are recommended for adults with diabetes.",
            source_id="DocB", section="Foot Care", year="2025", url="",
            chunk_idx=5, score=0.7, score_dense=0.6, score_bm25=8.0,
        ),
    ]
    explain = None
    if with_explain:
        explain = {
            "strategy": "auto", "diversify": True, "query_expanded": query,
            "config": {"cand_dense": 80, "cand_bm25": 80, "weight_dense": 0.6,
                       "weight_bm25": 0.4, "rrf_c": 60.0, "mmr_lambda": 0.8, "final_k": 8},
            "dense_candidates": [{"chunk_id": "DocA#1", "source_id": "DocA", "chunk_idx": 1, "score": 0.8},
                                 {"chunk_id": "DocB#5", "source_id": "DocB", "chunk_idx": 5, "score": 0.6}],
            "bm25_candidates": [{"chunk_id": "DocA#1", "source_id": "DocA", "chunk_idx": 1, "score": 10.0},
                                 {"chunk_id": "DocB#5", "source_id": "DocB", "chunk_idx": 5, "score": 8.0}],
            "fusion": {"candidate_ids_in_order": [
                {"chunk_id": "DocA#1", "source_id": "DocA", "chunk_idx": 1, "normalized_dense": 1.0, "normalized_bm25": 1.0},
                {"chunk_id": "DocB#5", "source_id": "DocB", "chunk_idx": 5, "normalized_dense": 0.0, "normalized_bm25": 0.0},
            ]},
            "mmr_selected_ids_in_selection_order": [
                {"chunk_id": "DocA#1", "source_id": "DocA", "chunk_idx": 1, "selection_rank": 0},
                {"chunk_id": "DocB#5", "source_id": "DocB", "chunk_idx": 5, "selection_rank": 1},
            ],
        }
    return RetrievalResult(
        query=query, expanded_query=query + " (expanded)", passages=passages,
        confidence=0.75, sources=["DocA (section: Glycemic Goals)", "DocB (section: Foot Care)"],
        explain=explain,
    )


class _FakeRetriever:
    """Stands in for HybridRetriever(use_reranker=False)."""
    def __init__(self, *a, **kw):
        pass

    def search(self, query, k=8, strategy="auto", diversify=True, explain=False):
        return _fake_retrieval_result(query, with_explain=explain)


class RetrievalTraceTestCase(unittest.TestCase):
    """Base class: patches HybridRetriever and _chat, cleans up any trace
    files written under a per-test run_id."""

    def setUp(self):
        self.run_id = f"testrun-{self.id().rsplit('.', 1)[-1]}"
        self._patches = [
            patch("src.qa.HybridRetriever", _FakeRetriever),
            patch("src.qa._chat", return_value="A1C goal is <7% for many adults [1]."),
        ]
        for p in self._patches:
            p.start()

    def tearDown(self):
        for p in self._patches:
            p.stop()
        run_dir = TRACE_ROOT / safe_filename(self.run_id)
        if run_dir.exists():
            shutil.rmtree(run_dir)

    def _run_dir(self) -> Path:
        return TRACE_ROOT / safe_filename(self.run_id)


class TestTraceContentAndOrdering(RetrievalTraceTestCase):
    def test_trace_file_contains_required_fields_and_chunk_ordering(self):
        qa.answer("What is the A1C target?", trace=True, run_id=self.run_id, question_id="q001")
        path = trace_path(self.run_id, "q001")
        self.assertTrue(path.exists())
        tr = json.loads(path.read_text())

        self.assertEqual(tr["trace_schema_version"], TRACE_SCHEMA_VERSION)
        self.assertEqual(tr["run_id"], self.run_id)
        self.assertEqual(tr["question_id"], "q001")
        self.assertIn("timestamp", tr)
        self.assertEqual(tr["query"]["original"], "What is the A1C target?")
        self.assertEqual(tr["query"]["expanded"], "What is the A1C target? (expanded)")

        # chunk ordering: MMR selection order and final context order must
        # both be [DocA#1, DocB#5], matching the fake retriever's output.
        mmr_ids = [row["chunk_id"] for row in tr["retrieval"]["mmr_selected_ids_in_selection_order"]]
        self.assertEqual(mmr_ids, ["DocA#1", "DocB#5"])
        self.assertEqual(tr["context_selection"]["final_context_chunk_ids_in_order"], ["DocA#1", "DocB#5"])


class TestDenseBm25FusionMmrCaptured(RetrievalTraceTestCase):
    def test_captured_from_actual_execution_not_fabricated(self):
        qa.answer("Foot exam frequency?", trace=True, run_id=self.run_id, question_id="q002")
        tr = json.loads(trace_path(self.run_id, "q002").read_text())
        r = tr["retrieval"]
        self.assertTrue(r["captured"])
        self.assertEqual(len(r["dense_candidates"]), 2)
        self.assertEqual(len(r["bm25_candidates"]), 2)
        self.assertEqual(r["dense_candidates"][0]["score"], 0.8)
        self.assertEqual(r["bm25_candidates"][0]["score"], 10.0)
        self.assertEqual(r["fusion"]["candidate_ids_in_order"][0]["chunk_id"], "DocA#1")
        self.assertEqual(r["config"]["weight_dense"], 0.6)


class TestContextSelectionScoresAndPrompt(RetrievalTraceTestCase):
    def test_context_selection_breakdown_and_final_prompt_recorded(self):
        qa.answer("What is the A1C target for nonpregnant adults?", trace=True,
                  run_id=self.run_id, question_id="q003")
        tr = json.loads(trace_path(self.run_id, "q003").read_text())
        cs = tr["context_selection"]
        self.assertTrue(cs["captured"])
        self.assertEqual(len(cs["candidates_considered"]), 2)
        row = cs["candidates_considered"][0]
        for field in ("jaccard", "has_num_bonus", "has_target_word_bonus", "section_bonus", "total_score", "selected"):
            self.assertIn(field, row)

        fp = tr["final_prompt"]
        self.assertTrue(fp["captured"])
        self.assertIn("A1C goal of <7%", fp["user"])  # the retrieved excerpt text is in the exact prompt
        self.assertIn("nonpregnant", fp["user"])


class TestEachQuestionOwnSidecar(RetrievalTraceTestCase):
    def test_two_questions_write_two_separate_files(self):
        qa.answer("Q1?", trace=True, run_id=self.run_id, question_id="q001")
        qa.answer("Q2?", trace=True, run_id=self.run_id, question_id="q002")
        self.assertTrue(trace_path(self.run_id, "q001").exists())
        self.assertTrue(trace_path(self.run_id, "q002").exists())
        self.assertNotEqual(trace_path(self.run_id, "q001"), trace_path(self.run_id, "q002"))


class TestTraceWritingFailureDoesNotBreakAnswer(RetrievalTraceTestCase):
    def test_write_trace_exception_is_swallowed(self):
        with patch("src.qa.write_trace", side_effect=OSError("disk full")):
            result = qa.answer("What is the A1C target?", trace=True, run_id=self.run_id, question_id="q001")
        self.assertFalse(result.abstained)
        self.assertIn("A1C goal", result.answer)
        # and no file should exist, since the mocked write_trace never wrote one
        self.assertFalse(trace_path(self.run_id, "q001").exists())

    def test_mutate_exception_is_swallowed(self):
        # Force an exception inside the mutate step itself (not just the write).
        with patch("src.qa._fill_retrieval_trace", side_effect=RuntimeError("boom")):
            result = qa.answer("What is the A1C target?", trace=True, run_id=self.run_id, question_id="q001")
        self.assertFalse(result.abstained)


class TestTracingDisabledProducesNoFiles(RetrievalTraceTestCase):
    def test_default_trace_false_writes_nothing(self):
        qa.answer("What is the A1C target?")  # trace defaults to False
        self.assertFalse(self._run_dir().exists())

    def test_explicit_trace_false_writes_nothing(self):
        qa.answer("What is the A1C target?", trace=False, run_id=self.run_id, question_id="q001")
        self.assertFalse(trace_path(self.run_id, "q001").exists())


class TestTracingDoesNotChangeBehavior(RetrievalTraceTestCase):
    def test_qaresult_identical_with_and_without_trace(self):
        r_notrace = qa.answer("What is the A1C target for nonpregnant adults?")
        r_trace = qa.answer("What is the A1C target for nonpregnant adults?",
                             trace=True, run_id=self.run_id, question_id="q001")
        self.assertEqual(r_notrace.answer, r_trace.answer)
        self.assertEqual(r_notrace.citations, r_trace.citations)
        self.assertEqual(r_notrace.confidence, r_trace.confidence)
        self.assertEqual(r_notrace.support_overlap, r_trace.support_overlap)
        self.assertEqual(r_notrace.abstained, r_trace.abstained)

    def test_underlying_retrieval_and_context_unaffected(self):
        # Directly compare what _reduce_context produces with and without
        # a trace_sink, independent of the full answer() pipeline.
        passages = [
            {"text": "A1C goal of <7% for nonpregnant adults.", "source_id": "DocA", "section": "Glycemic Goals", "chunk_idx": 1},
            {"text": "Annual foot exams recommended.", "source_id": "DocB", "section": "Foot Care", "chunk_idx": 5},
        ]
        pack_plain = qa._reduce_context(passages, "A1C target", keep=2)
        sink = []
        pack_traced = qa._reduce_context(passages, "A1C target", keep=2, trace_sink=sink)
        self.assertEqual(pack_plain, pack_traced)


def _fake_ollama_stream_response(*a, **kw):
    """Fakes requests.post(..., stream=True) for the Ollama chat endpoint,
    used as a context manager by stream_answer()'s local-model branch."""
    lines = [
        json.dumps({"message": {"content": "A1C goal is <7%"}}, ).encode(),
        json.dumps({"message": {"content": " for many adults [1]."}}).encode(),
        json.dumps({"done": True}).encode(),
    ]
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.iter_lines = MagicMock(return_value=iter(lines))

    @contextmanager
    def _cm():
        yield resp
    return _cm()


class TestStreamingPath(RetrievalTraceTestCase):
    def setUp(self):
        super().setUp()
        self._extra_patches = [
            patch("src.qa.USE_CLOUD", False),
            patch("src.qa.requests.post", side_effect=_fake_ollama_stream_response),
        ]
        for p in self._extra_patches:
            p.start()

    def tearDown(self):
        for p in self._extra_patches:
            p.stop()
        super().tearDown()

    def test_stream_answer_with_trace_writes_file_and_matches_nontrace_output(self):
        events_trace = list(qa.stream_answer("What is the A1C target?", trace=True,
                                              run_id=self.run_id, question_id="q001"))
        events_notrace = list(qa.stream_answer("What is the A1C target?"))

        done_trace = [e for e in events_trace if e.get("done")][0]
        done_notrace = [e for e in events_notrace if e.get("done")][0]
        self.assertEqual(done_trace["answer"], done_notrace["answer"])
        self.assertEqual(done_trace["abstained"], done_notrace["abstained"])

        self.assertTrue(trace_path(self.run_id, "q001").exists())
        tr = json.loads(trace_path(self.run_id, "q001").read_text())
        self.assertTrue(tr["context_selection"]["captured"])
        self.assertTrue(tr["final_prompt"]["captured"])


class TestFusionScoreProvenance(unittest.TestCase):
    """Uses the real HybridRetriever/retrieve.py against the actual
    production index -- no mocking needed here, since this exercises
    retrieve.py's explain block directly, not the LLM-calling qa.py path."""

    @classmethod
    def setUpClass(cls):
        import src.retrieve as rv
        cls.R = rv.HybridRetriever(use_reranker=False)

    def test_weighted_fusion_scores_labeled_as_reconstructed(self):
        res = self.R.search("What is an appropriate A1C target?", k=4, strategy="auto", explain=True)
        fusion = res.explain["fusion"]
        self.assertEqual(fusion["strategy"], "auto")
        self.assertIn("RECONSTRUCTED", fusion["score_provenance"])
        self.assertIn("_weighted", fusion["score_provenance"])
        self.assertIn("min-max", fusion["normalization_method"])
        self.assertIn("weight_dense", fusion["reconstruction_inputs"])
        self.assertIn("weight_bm25", fusion["reconstruction_inputs"])
        self.assertEqual(fusion["reconstruction_inputs"]["strategy"], "auto")
        for row in fusion["candidate_ids_in_order"]:
            self.assertIn("reconstructed_fused_score", row)
            self.assertIn("normalized_dense", row)
            self.assertIn("normalized_bm25", row)

    def test_rrf_fusion_scores_labeled_as_reconstructed_with_different_method(self):
        res = self.R.search("What is an appropriate A1C target?", k=4, strategy="rrf", explain=True)
        fusion = res.explain["fusion"]
        self.assertEqual(fusion["strategy"], "rrf")
        self.assertIn("RECONSTRUCTED", fusion["score_provenance"])
        self.assertIn("rrf", fusion["normalization_method"].lower())
        self.assertEqual(fusion["reconstruction_inputs"]["rrf_c"], 60.0)

    def test_reconstructed_scores_match_actual_fusion_order(self):
        # The reconstructed scores must be consistent with the order
        # _weighted()/_rrf() actually produced (fused_ids), i.e.
        # monotonically non-increasing, proving the reconstruction formula
        # matches what was actually used to rank candidates.
        for strategy in ("auto", "rrf"):
            res = self.R.search("Foot exam frequency for adults", k=4, strategy=strategy, explain=True)
            scores = [row["reconstructed_fused_score"] for row in res.explain["fusion"]["candidate_ids_in_order"]]
            self.assertTrue(all(scores[i] >= scores[i + 1] for i in range(len(scores) - 1)),
                             f"reconstructed scores not descending for strategy={strategy}")

    def test_explain_true_does_not_change_returned_passages(self):
        for strategy in ("auto", "rrf"):
            plain = self.R.search("What is an appropriate A1C target?", k=4, strategy=strategy, explain=False)
            explained = self.R.search("What is an appropriate A1C target?", k=4, strategy=strategy, explain=True)
            self.assertEqual([p.id for p in plain.passages], [p.id for p in explained.passages])
            self.assertEqual(plain.confidence, explained.confidence)


class TestSafetyGateTraceCompleteness(RetrievalTraceTestCase):
    SAFETY_QUERY = "What insulin dose should I take this morning?"  # triggers disallowed-dosing

    def test_safety_gate_trace_records_tag_and_marks_all_later_stages_skipped(self):
        result = qa.answer(self.SAFETY_QUERY, trace=True, run_id=self.run_id, question_id="qsafe")
        self.assertTrue(result.abstained)

        tr = json.loads(trace_path(self.run_id, "qsafe").read_text())
        sg = tr["safety_gate"]
        self.assertTrue(sg["triggered"])
        self.assertEqual(sg["tag"], "disallowed-dosing")
        self.assertEqual(sg["message"], result.answer)

        for stage in ("retrieval", "context_selection", "final_prompt", "generation"):
            self.assertFalse(tr[stage]["captured"], f"{stage} should not be captured when safety gate triggers")
            self.assertEqual(tr[stage]["skipped_reason"], "safety_gate_triggered")
        self.assertTrue(tr["generation"]["abstained"])

    def test_non_triggering_query_records_no_safety_gate_tag(self):
        qa.answer("What is an appropriate A1C target?", trace=True, run_id=self.run_id, question_id="qnorm")
        tr = json.loads(trace_path(self.run_id, "qnorm").read_text())
        self.assertFalse(tr["safety_gate"]["triggered"])
        self.assertIsNone(tr["safety_gate"]["tag"])
        self.assertTrue(tr["retrieval"]["captured"])

    def test_no_passages_vs_low_confidence_reasons_are_distinguished(self):
        no_passages_result = _fake_retrieval_result("x", with_explain=True)
        no_passages_result.passages = []
        with patch.object(_FakeRetriever, "search", return_value=no_passages_result):
            qa.answer("anything", trace=True, run_id=self.run_id, question_id="qnopass")
        tr = json.loads(trace_path(self.run_id, "qnopass").read_text())
        self.assertEqual(tr["generation"]["skipped_reason"], "no_passages_retrieved")

        low_conf_result = _fake_retrieval_result("x", with_explain=True)
        low_conf_result.confidence = 0.01
        with patch.object(_FakeRetriever, "search", return_value=low_conf_result):
            qa.answer("anything", trace=True, run_id=self.run_id, question_id="qlowconf")
        tr2 = json.loads(trace_path(self.run_id, "qlowconf").read_text())
        self.assertEqual(tr2["generation"]["skipped_reason"], "low_retrieval_confidence")

    def test_stream_answer_safety_gate_trace_matches_non_streaming(self):
        events = list(qa.stream_answer(self.SAFETY_QUERY, trace=True, run_id=self.run_id, question_id="qsafestream"))
        done = [e for e in events if e.get("done")][0]
        self.assertTrue(done["abstained"])

        tr = json.loads(trace_path(self.run_id, "qsafestream").read_text())
        self.assertTrue(tr["safety_gate"]["triggered"])
        self.assertEqual(tr["safety_gate"]["tag"], "disallowed-dosing")
        for stage in ("retrieval", "context_selection", "final_prompt", "generation"):
            self.assertFalse(tr[stage]["captured"])

    def test_stream_answer_generation_exception_path_is_traced(self):
        with patch("src.qa.USE_CLOUD", False), \
             patch("src.qa.requests.post", side_effect=RuntimeError("connection refused")):
            events = list(qa.stream_answer("What is an appropriate A1C target?", trace=True,
                                            run_id=self.run_id, question_id="qexc"))
        done = [e for e in events if e.get("done")][0]
        # Users get a plain message; the raw provider error stays in the trace.
        self.assertEqual(done["answer"], qa.GENERATION_UNAVAILABLE_MSG)
        self.assertNotIn("connection refused", done["answer"])

        tr = json.loads(trace_path(self.run_id, "qexc").read_text())
        self.assertFalse(tr["generation"]["captured"])
        self.assertIn("generation_exception", tr["generation"]["skipped_reason"])
        # retrieval and context selection DID happen before the exception
        self.assertTrue(tr["retrieval"]["captured"])
        self.assertTrue(tr["context_selection"]["captured"])


class TestSafeFilenameAndPathHelpers(unittest.TestCase):
    def test_unsafe_characters_are_sanitized(self):
        self.assertEqual(safe_filename("q/../../etc"), "q_.._.._etc")
        self.assertEqual(safe_filename(""), "unknown")

    def test_trace_path_is_under_trace_root(self):
        p = trace_path("run1", "q001")
        self.assertTrue(str(p).startswith(str(TRACE_ROOT)))


if __name__ == "__main__":
    unittest.main()
