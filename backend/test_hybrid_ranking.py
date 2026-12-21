"""
backend/test_hybrid_ranking.py

Test suite for Weighted Hybrid Ranking combination (0.6 Semantic + 0.2 Existing + 0.2 Graph).
"""

import unittest
from ranking.ranking_engine import compute_hybrid_score, rank_repository_hybrid


class TestHybridRanking(unittest.TestCase):

    def test_compute_hybrid_score_calculation(self):
        # Example test: 0.6 * 0.9 + 0.2 * 0.8 + 0.2 * 0.7 = 0.54 + 0.16 + 0.14 = 0.84
        score = compute_hybrid_score(
            semantic_score=0.9,
            existing_score=0.8,
            graph_relevance=0.7,
            w_semantic=0.6,
            w_existing=0.2,
            w_graph=0.2,
        )
        self.assertEqual(score, 0.84)

    def test_hybrid_score_boundary_clamping(self):
        max_score = compute_hybrid_score(1.0, 1.0, 1.0, 0.6, 0.2, 0.2)
        min_score = compute_hybrid_score(0.0, 0.0, 0.0, 0.6, 0.2, 0.2)
        self.assertEqual(max_score, 1.0)
        self.assertEqual(min_score, 0.0)

    def test_hybrid_ranking_integration(self):
        results = rank_repository_hybrid(".", query="password reset authentication", top_k=3)
        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)

        for item in results:
            self.assertIn("final_score", item)
            self.assertIn("score_breakdown", item)
            bd = item["score_breakdown"]
            self.assertIn("semantic_score", bd)
            self.assertIn("existing_score", bd)
            self.assertIn("graph_relevance", bd)


def main():
    print("==================================================")
    print("Starting Hybrid Ranking Test")
    print("==================================================")

    sem, ext, gr = 0.91, 0.84, 0.77
    final = compute_hybrid_score(sem, ext, gr, 0.6, 0.2, 0.2)

    print("\nFormula Test:")
    print(f"Final Score = (0.6 * {sem}) + (0.2 * {ext}) + (0.2 * {gr})")
    print(f"Calculated Final Score: {final}")

    print("\nExecuting rank_repository_hybrid ('.' repo)...")
    results = rank_repository_hybrid(".", query="Where is password reset implemented?", top_k=3)

    print("\nHybrid Ranking Results:")
    for idx, item in enumerate(results, 1):
        print(f"\n{idx}. File: {item.get('file')} | Symbol: {item.get('symbol')}")
        print(f"   Final Score: {item.get('final_score')}")
        bd = item.get("score_breakdown", {})
        print(f"   Breakdown: 0.6 * Semantic({bd.get('semantic_score')}) + 0.2 * Existing({bd.get('existing_score')}) + 0.2 * Graph({bd.get('graph_relevance')})")

    print("\nRunning unittest suite...")
    unittest.main(exit=False)


if __name__ == "__main__":
    main()
