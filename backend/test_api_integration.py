"""
test_api_integration.py

Integration test suite for FastAPI repository analysis endpoints:
- POST /repository/analyze
- GET /repository/{id}/files
- GET /repository/{id}/graph
- GET /repository/{id}/dependencies/{file_path}
- GET /repository/{id}/impact/{file_path}
- GET /repository/{id}/statistics
"""

from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from app import app


class TestAPIIntegration(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.sample_repo = Path(self.tmp_dir.name) / "sample_repo"
        self.sample_repo.mkdir()

        # Create sample source files: main.py -> utils.py
        f1 = self.sample_repo / "main.py"
        f1.write_text("import utils\n\ndef start(): pass", encoding="utf-8")

        f2 = self.sample_repo / "utils.py"
        f2.write_text("def helper(): pass", encoding="utf-8")

        # Analyze repo first to populate cache
        payload = {"repo_path": str(self.sample_repo)}
        resp = self.client.post("/repository/analyze", json=payload)
        self.assertEqual(resp.status_code, 200)
        self.analysis_data = resp.json()
        self.repo_id = self.analysis_data["repository_id"]

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_home_route(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "OpenSource Navigator API")

    def test_analyze_endpoint(self):
        self.assertEqual(self.analysis_data["repository_name"], "sample_repo")
        self.assertEqual(self.analysis_data["total_files_scanned"], 2)
        self.assertIn("ir", self.analysis_data)
        self.assertIn("graph", self.analysis_data)

    def test_get_files_endpoint(self):
        resp = self.client.get(f"/repository/{self.repo_id}/files")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["total_files"], 2)

    def test_get_graph_endpoint(self):
        resp = self.client.get(f"/repository/{self.repo_id}/graph?format=react_flow")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("nodes", data)

    def test_get_dependencies_endpoint(self):
        resp = self.client.get(f"/repository/{self.repo_id}/dependencies/main.py")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("dependencies", data)

    def test_get_impact_endpoint(self):
        resp = self.client.get(f"/repository/{self.repo_id}/impact/utils.py?max_depth=2")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("total_affected_nodes", data)

    def test_get_statistics_endpoint(self):
        resp = self.client.get(f"/repository/{self.repo_id}/statistics")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("graph_statistics", data)

    def test_get_chunks_endpoint(self):
        resp = self.client.get(f"/repository/{self.repo_id}/chunks")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("chunks", data)
        self.assertEqual(data["repository_id"], self.repo_id)

    def test_nonexistent_repository(self):
        resp = self.client.get("/repository/nonexistent_id/files")
        self.assertEqual(resp.status_code, 404)



if __name__ == "__main__":
    unittest.main()
