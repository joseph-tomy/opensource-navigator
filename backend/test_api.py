import sys
import types
import unittest
import unittest.mock as mock
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from app import app


class TestAPIEndpoints(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp_dir.name)

        # Create multi-lang repository files for API testing
        (self.repo / "main.py").write_text("import helper\n\ndef run():\n    pass\n", encoding="utf-8")
        (self.repo / "helper.py").write_text("class Helper:\n    pass\n", encoding="utf-8")
        (self.repo / "app.js").write_text("import main from './main';\nfunction start() {}\n", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_home_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "OpenSource Navigator API")

    def test_repository_graph_endpoint(self):
        response = self.client.post("/repository/graph", json={
            "repo_path": str(self.repo),
            "issue": "test"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("nodes", data)
        self.assertIn("edges", data)
        self.assertIn("main.py", [n["name"] for n in data["nodes"]])

    def test_repository_graph_invalid_path_returns_400(self):
        response = self.client.post("/repository/graph", json={
            "repo_path": str(self.repo / "does_not_exist"),
            "issue": "test"
        })
        self.assertEqual(response.status_code, 400)

    def test_issue_analyze_endpoint(self):
        response = self.client.post("/issue/analyze", json={
            "repo_path": str(self.repo),
            "issue": "start app"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["issue_description"], "start app")
        self.assertGreater(data["total_matches"], 0)
        self.assertIn("top_matched_symbols", data)

    def test_issue_analyze_invalid_path_returns_400(self):
        response = self.client.post("/issue/analyze", json={
            "repo_path": str(self.repo / "does_not_exist"),
            "issue": "start app"
        })
        self.assertEqual(response.status_code, 400)

    def test_ranking_and_post_search_endpoints(self):
        fake_embedder = mock.MagicMock()
        fake_embedder.embed_many.side_effect = lambda texts: [[0.1] * 384 for _ in texts]
        fake_embedder.embed.return_value = [0.1] * 384
        fake_embedder.dimension.return_value = 384

        fake_es = types.ModuleType("embeddings.embedding_service")
        fake_es.EmbeddingService = object
        fake_es.get_embedding_service = lambda: fake_embedder

        with mock.patch.dict(sys.modules, {"embeddings.embedding_service": fake_es}):
            # Analyze first to get repo_id
            analyze_resp = self.client.post("/repository/analyze", json={"repo_path": str(self.repo)})
            self.assertEqual(analyze_resp.status_code, 200)
            repo_id = analyze_resp.json()["repository_id"]

            # POST /search with JSON body
            search_resp = self.client.post(f"/repository/{repo_id}/search", json={"query": "start app", "top_k": 2})
            self.assertEqual(search_resp.status_code, 200)
            self.assertEqual(search_resp.json()["query"], "start app")
            self.assertLessEqual(len(search_resp.json()["results"]), 2)

            # GET /search with query param
            get_search_resp = self.client.get(f"/repository/{repo_id}/search?q=start&top_k=2")
            self.assertEqual(get_search_resp.status_code, 200)

            # POST /ranking/
            response = self.client.post("/ranking/", json={
                "repo_path": repo_id,
                "issue": "start app"
            })
            self.assertEqual(response.status_code, 200)
            ranking = response.json()
            self.assertGreater(len(ranking), 0)
            self.assertIn("file", ranking[0])
            self.assertIn("final_score", ranking[0])


if __name__ == "__main__":
    unittest.main()
