"""
test_centrality.py

Unit tests for Degree Centrality, Betweenness Centrality, and Top Central Nodes analysis.
"""

from pathlib import Path
import tempfile
import unittest

from graph.centrality import CentralityError, CentralityReport, betweenness_centrality, degree_centrality, top_central_nodes
from graph.graph import RepositoryGraph
from graph.graph_builder import build_repository_graph
from ir.converter import convert_repo_to_ir


class TestCentrality(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        # Star topology around hub.py
        # f1 -> hub, f2 -> hub, f3 -> hub, hub -> database
        f1 = tmp_path / "auth.py"
        f1.write_text("import hub", encoding="utf-8")

        f2 = tmp_path / "user.py"
        f2.write_text("import hub", encoding="utf-8")

        f3 = tmp_path / "payment.py"
        f3.write_text("import hub", encoding="utf-8")

        f4 = tmp_path / "hub.py"
        f4.write_text("import database", encoding="utf-8")

        f5 = tmp_path / "database.py"
        f5.write_text("pass", encoding="utf-8")

        parsed_files = [
            (str(f1), {"file_name": "auth.py", "imports": ["hub"]}),
            (str(f2), {"file_name": "user.py", "imports": ["hub"]}),
            (str(f3), {"file_name": "payment.py", "imports": ["hub"]}),
            (str(f4), {"file_name": "hub.py", "imports": ["database"]}),
            (str(f5), {"file_name": "database.py"}),
        ]

        repo_ir = convert_repo_to_ir(parsed_files, "CentralityTestRepo", str(tmp_path))
        self.graph = build_repository_graph(repo_ir)

        self.hub_id = repo_ir.files[3].id

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_degree_centrality(self):
        deg_scores = degree_centrality(self.graph, mode="all")
        self.assertIsInstance(deg_scores, dict)
        self.assertIn(self.hub_id, deg_scores)

        in_deg_scores = degree_centrality(self.graph, mode="in")
        self.assertIsInstance(in_deg_scores, dict)

    def test_betweenness_centrality(self):
        bt_scores = betweenness_centrality(self.graph)
        self.assertIsInstance(bt_scores, dict)
        self.assertIn(self.hub_id, bt_scores)

    def test_top_central_nodes(self):
        report = top_central_nodes(self.graph, metric="degree", limit=5)
        self.assertIsInstance(report, CentralityReport)
        self.assertEqual(report.metric, "degree")
        self.assertGreater(len(report.top_nodes), 0)

        # hub.py or repo node should be at or near top
        top_ids = [n.node_id for n in report.top_nodes]
        self.assertIn(self.hub_id, top_ids)

    def test_centrality_errors(self):
        with self.assertRaises(CentralityError):
            degree_centrality(self.graph, mode="invalid_mode")

        with self.assertRaises(CentralityError):
            top_central_nodes(self.graph, metric="invalid_metric")


if __name__ == "__main__":
    unittest.main()
