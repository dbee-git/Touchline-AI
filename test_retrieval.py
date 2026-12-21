"""Run with python -m unittest test_retrieval, without model downloads."""
import os
import unittest
from unittest.mock import patch
import numpy as np
import retrieval as r


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        r.clear_document_cache()
        self.addCleanup(r.clear_document_cache)

    def test_empty(self):
        self.assertEqual(r.retrieve("goal", []), [])
        self.assertEqual(r.retrieve("the", ["goal"]), [])
        self.assertEqual(r.retrieve("goal", ["goal"], k=0), [])

    def test_concepts_and_context(self):
        docs = ["Sunday keeper saved a penalty", "Saturday keeper saved a penalty"]
        hits = r.retrieve("Saturday spot kick", docs, dense=False)
        self.assertEqual(hits[0][0], 1)
        self.assertGreater(hits[0][1], 0)
        self.assertEqual(hits[0][2], 0)

    @patch.object(r, "enabled", False)
    def test_fallback(self):
        self.assertEqual(r.retrieve("salary", ["A forward scored twice"]), [])

    @patch.object(r, "build_document_index")
    @patch.dict(os.environ, {"TOUCHLINE_CACHE_DOCUMENTS": "0"})
    def test_disabled(self, build):
        for _ in range(2):
            r.document_index(("private",))
        self.assertEqual(build.call_count, 2)
        self.assertEqual(r.document_cache_info().currsize, 0)

    @patch.object(r, "build_document_index")
    @patch.dict(os.environ, {"TOUCHLINE_CACHE_DOCUMENTS": "1"})
    def test_reuse_order_and_bounds(self, build):
        for docs in [("a", "b"), ("a", "b"), ("b", "a"), ("a", "c")]:
            r.document_index(docs)
        self.assertEqual(build.call_count, 3)
        for i in range(10):
            r.document_index((str(i),))
        self.assertEqual(r.document_cache_info().currsize, 8)
        r.clear_document_cache()
        r.document_index(("x" * 200001,))
        self.assertEqual(r.document_cache_info().currsize, 0)

    @patch.object(r, "enabled", True)
    @patch.object(r, "embed", return_value=np.ones((1, 2)))
    @patch.object(r, "document_index")
    def test_dense_score_alignment(self, index, embed):
        index.return_value.search.return_value = (
            np.array([[.91, .10]]), np.array([[1, 0]])
        )
        hits = r.retrieve("strike", ["keeper", "goal"])
        self.assertEqual(hits, [(1, 0.0, .91)])

    def test_wrong_day_never_fills_spare_slots(self):
        docs = ["Friday goal", "Saturday goal", "Sunday goal"]
        self.assertEqual([i for i,*_ in r.retrieve("Sat goal", docs, dense=False)], [1])
        self.assertFalse(r.retrieve("Monday goal", docs, dense=False))
        self.assertFalse(r.retrieve("2024 goal", ["2023 goal"], dense=False))

    def test_fact_guard_keeps_original_indices(self):
        docs = ["Vale scored twice", "Attendance was 24000"]
        self.assertEqual(r.retrieve("Vale salary", docs, dense=False), [])
        self.assertEqual(r.retrieve("attendance", docs, dense=False)[0][0], 1)

    def test_fact_guards_abstain_on_unanswerable_fact_types(self):
        docs = ["Vale scored twice on Saturday", "Reed saved a penalty on Sunday"]
        for query in ("Who captained the side?", "What formation was used?",
                      "How large was the win bonus?",
                      "When does the contract expire?",
                      "Which club sold the winger?",
                      "Who lifted the trophy?"):
            self.assertEqual(r.retrieve(query, docs, dense=False), [], query)
        # A passage that does mention the fact type stays eligible.
        docs.append("Vale captained the side and lifted the trophy")
        self.assertEqual(r.retrieve("Who captained the side?", docs,
                                    dense=False)[0][0], 2)

    def test_officials_as_actors_do_not_trigger_referee_guard(self):
        docs = ["Vale had a goal ruled out after officials reviewed the footage",
                "Reed scored twice"]
        hits = r.retrieve("Whose goal was ruled out after officials reviewed it?",
                          docs, dense=False)
        self.assertTrue(hits and hits[0][0] == 0)

    def test_event_reranking_preserves_requested_day(self):
        docs = ["Sunday keeper saved penalties", "Friday shootout"]
        hits = r.retrieve("Friday spot kicks", docs, dense=False)
        self.assertEqual([i for i, *_ in hits], [1])
