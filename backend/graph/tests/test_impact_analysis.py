"""
test_impact_analysis.py

Unit tests for Dependencies, Dependents, and Impact Analysis algorithms.
"""

from pathlib import Path
import tempfile
import unittest

from graph.graph import RepositoryGraph
from graph.graph_builder import build_repository_graph
from graph.impact_analysis import ImpactAnalysisError, ImpactAnalysisReport, get_dependencies, get_dependents, get_impact
from ir.converter import convert_repo_to_ir


class TestImpactAnalysis(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        # Reverse chain: database.py <- user_service.py <- auth.py <- api.py
        f1 = tmp_path / "api.py"
        f1.write_text("import auth", encoding="utf-8")

        f2 = tmp_path / "auth.py"
        f2.write_text("import user_service", encoding="utf-8")

        f3 = tmp_path / "user_service.py"
        f3.write_text("import database", encoding="utf-8")

        f4 = tmp_path / "database.py"
        f4.write_text("def connect(): pass", encoding="utf-8")

        parsed_files = [
            (str(f1), {"file_name": "api.py", "imports": ["auth"]}),
            (str(f2), {"file_name": "auth.py", "imports": ["user_service"]}),
            (str(f3), {"file_name": "user_service.py", "imports": ["database"]}),
            (str(f4), {"file_name": "database.py", "functions": ["connect"]}),
        ]

        repo_ir = convert_repo_to_ir(parsed_files, "ImpactTestRepo", str(tmp_path))
        self.graph = build_repository_graph(repo_ir)

        self.api_id = repo_ir.files[0].id
        self.auth_id = repo_ir.files[1].id
        self.user_id = repo_ir.files[2].id
        self.db_id = repo_ir.files[3].id

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_get_dependencies(self):
        deps = get_dependencies(self.graph, self.api_id)
        dep_ids = [d.id for d in deps]
        self.assertIn(self.auth_id, dep_ids)

    def test_get_dependents(self):
        dependents = get_dependents(self.graph, self.db_id)
        dependent_ids = [d.id for d in dependents]
        self.assertIn(self.user_id, dependent_ids)

    def test_get_impact_reverse_traversal(self):
        # If database.py changes, user_service, auth, and api should be impacted
        report = get_impact(self.graph, self.db_id, max_depth=3)
        self.assertIsInstance(report, ImpactAnalysisReport)
        self.assertEqual(report.target_node_id, self.db_id)
        self.assertGreaterEqual(report.total_affected_nodes, 3)

        impacted_ids = [node.node_id for node in report.impacted_nodes]
        self.assertIn(self.user_id, impacted_ids)
        self.assertIn(self.auth_id, impacted_ids)
        self.assertIn(self.api_id, impacted_ids)

    def test_impact_analysis_errors(self):
        with self.assertRaises(ImpactAnalysisError):
            get_dependencies(self.graph, "nonexistent_node")

        with self.assertRaises(ImpactAnalysisError):
            get_impact(self.graph, self.db_id, max_depth=0)


if __name__ == "__main__":
    unittest.main()
