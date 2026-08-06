import unittest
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
        (self.repo / "main.py").write_text("import helper\n", encoding="utf-8")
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
        self.assertIn("main.py", data["nodes"])

    def test_issue_analyze_endpoint(self):
        response = self.client.post("/issue/analyze", json={
            "repo_path": str(self.repo),
            "issue": "start app"
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["issue"], "start app")
        self.assertIn("matches", data)

    def test_ranking_endpoint(self):
        response = self.client.post("/ranking/", json={
            "repo_path": str(self.repo),
            "issue": "start app"
        })
        self.assertEqual(response.status_code, 200)
        ranking = response.json()
        self.assertTrue(len(ranking) >= 3)
        self.assertIn("file", ranking[0])
        self.assertIn("final_score", ranking[0])


if __name__ == "__main__":
    unittest.main()
