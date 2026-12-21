"""
backend/test_graph_ai_search.py

Test suite verifying FAISS vector search + Repository Knowledge Graph relationship enrichment (Part 6).
"""

import unittest
from services.analysis_service import run_repository_analysis, search_repository_code


class TestGraphAISearch(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Run analysis on local backend repository to populate IR and Knowledge Graph
        cls.result = run_repository_analysis(".")
        cls.repo_id = cls.result.repository_id

    def test_search_results_contain_graph_context(self):
        query = "Where is password reset or user authentication?"
        results = search_repository_code(self.repo_id, query=query, top_k=3)

        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)

        for item in results:
            self.assertIn("file", item)
            self.assertIn("symbol", item)
            self.assertIn("similarity_score", item)
            self.assertIn("graph_context", item)

            graph_ctx = item["graph_context"]
            self.assertIn("imports", graph_ctx)
            self.assertIn("calls", graph_ctx)
            self.assertIn("depends_on", graph_ctx)


def main():
    print("==================================================")
    print("Starting Part 6: Graph + AI Search Test")
    print("==================================================")

    result = run_repository_analysis(".")
    repo_id = result.repository_id

    query = "Where is password reset or user authentication?"
    print(f"\nQuerying: '{query}'")
    results = search_repository_code(repo_id, query=query, top_k=3)

    print(f"\nFound {len(results)} matches:\n")
    for idx, item in enumerate(results, 1):
        print(f"Match #{idx}: {item['file']} -> {item['symbol']} (Similarity: {item['similarity_score']})")
        ctx = item.get("graph_context", {})
        print("   |")
        print(f"   |-- imports -> {ctx.get('imports', [])}")
        print(f"   |-- calls -> {ctx.get('calls', [])}")
        print(f"   +-- depends_on -> {ctx.get('depends_on', [])}\n")


    print("Running unittest suite...")
    unittest.main(exit=False)


if __name__ == "__main__":
    main()
