"""
test_traversal.py

Unit tests for BFS, DFS, and Weighted Traversal algorithms.
"""

from pathlib import Path
import tempfile
import unittest

from graph.graph_builder import build_repository_graph
from graph.node import NodeType
from graph.traversal import TraversalError, bfs, dfs, weighted_traversal
from ir.converter import convert_repo_to_ir
from ir.models import CallIR


class TestGraphTraversal(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        f1 = tmp_path / "app.py"
        f1.write_text("import auth", encoding="utf-8")

        f2 = tmp_path / "auth.py"
        f2.write_text("import database\nimport logger", encoding="utf-8")

        f3 = tmp_path / "database.py"
        f3.write_text("def connect(): pass", encoding="utf-8")

        f4 = tmp_path / "logger.py"
        f4.write_text("def log(): pass", encoding="utf-8")

        parsed_files = [
            (str(f1), {"file_name": "app.py", "imports": ["auth"]}),
            (str(f2), {"file_name": "auth.py", "imports": ["database", "logger"]}),
            (str(f3), {"file_name": "database.py", "functions": ["connect"]}),
            (str(f4), {"file_name": "logger.py", "functions": ["log"]}),
        ]

        repo_ir = convert_repo_to_ir(parsed_files, "TraversalTestRepo", str(tmp_path))
        self.graph = build_repository_graph(repo_ir)

        # Retrieve file IDs
        self.app_id = repo_ir.files[0].id
        self.auth_id = repo_ir.files[1].id
        self.db_id = repo_ir.files[2].id
        self.logger_id = repo_ir.files[3].id

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_bfs(self):
        res = bfs(self.graph, self.app_id)
        self.assertEqual(res.traversal_type, "BFS")
        self.assertEqual(res.visited_ids[0], self.app_id)
        self.assertIn(self.auth_id, res.visited_ids)

        # Test max depth = 1
        res_depth1 = bfs(self.graph, self.app_id, max_depth=1)
        self.assertIn(self.auth_id, res_depth1.visited_ids)
        self.assertNotIn(self.db_id, res_depth1.visited_ids)

    def test_dfs(self):
        res = dfs(self.graph, self.app_id)
        self.assertEqual(res.traversal_type, "DFS")
        self.assertEqual(res.visited_ids[0], self.app_id)
        self.assertIn(self.auth_id, res.visited_ids)

    def test_weighted_traversal(self):
        res = weighted_traversal(self.graph, self.auth_id)
        self.assertEqual(res.traversal_type, "WEIGHTED")
        self.assertEqual(res.visited_ids[0], self.auth_id)
        self.assertGreater(len(res.visited_ids), 1)

    def test_traversal_errors(self):
        with self.assertRaises(TraversalError):
            bfs(self.graph, "nonexistent_node")

        with self.assertRaises(TraversalError):
            dfs(self.graph, self.app_id, max_depth=-1)

        with self.assertRaises(TraversalError):
            weighted_traversal(self.graph, self.app_id, max_nodes=0)


if __name__ == "__main__":
    unittest.main()
