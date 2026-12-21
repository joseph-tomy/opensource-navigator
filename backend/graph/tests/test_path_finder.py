"""
test_path_finder.py

Unit tests for Shortest Path, Shortest Distance, and Bounded All Paths algorithms.
"""

from pathlib import Path
import tempfile
import unittest

from graph.edge import EdgeType, GraphEdge
from graph.graph import RepositoryGraph
from graph.graph_builder import build_repository_graph
from graph.path_finder import PathError, PathResult, find_paths, shortest_distance, shortest_path
from ir.converter import convert_repo_to_ir
from ir.models import CallIR, ClassIR, FileIR, FunctionIR, ImportIR, RepositoryIR


class TestPathFinder(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        # APIController -> AuthService -> UserService -> Database
        f1 = tmp_path / "api_controller.py"
        f1.write_text("import auth_service", encoding="utf-8")

        f2 = tmp_path / "auth_service.py"
        f2.write_text("import user_service", encoding="utf-8")

        f3 = tmp_path / "user_service.py"
        f3.write_text("import database", encoding="utf-8")

        f4 = tmp_path / "database.py"
        f4.write_text("def query(): pass", encoding="utf-8")

        parsed_files = [
            (str(f1), {"file_name": "api_controller.py", "imports": ["auth_service"]}),
            (str(f2), {"file_name": "auth_service.py", "imports": ["user_service"]}),
            (str(f3), {"file_name": "user_service.py", "imports": ["database"]}),
            (str(f4), {"file_name": "database.py", "functions": ["query"]}),
        ]

        repo_ir = convert_repo_to_ir(parsed_files, "PathTestRepo", str(tmp_path))
        self.graph = build_repository_graph(repo_ir)

        self.api_id = repo_ir.files[0].id
        self.auth_id = repo_ir.files[1].id
        self.user_id = repo_ir.files[2].id
        self.db_id = repo_ir.files[3].id

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_shortest_path_weighted(self):
        res = shortest_path(self.graph, self.api_id, self.db_id, weighted=True)
        self.assertIsInstance(res, PathResult)
        self.assertEqual(res.source_id, self.api_id)
        self.assertEqual(res.target_id, self.db_id)
        self.assertEqual(res.hop_count, 3)
        self.assertEqual(res.path_ids, [self.api_id, self.auth_id, self.user_id, self.db_id])

    def test_shortest_path_unweighted(self):
        res = shortest_path(self.graph, self.api_id, self.db_id, weighted=False)
        self.assertEqual(res.hop_count, 3)
        self.assertEqual(res.path_ids, [self.api_id, self.auth_id, self.user_id, self.db_id])

    def test_shortest_distance(self):
        dist = shortest_distance(self.graph, self.api_id, self.db_id)
        self.assertGreater(dist, 0.0)
        self.assertNotEqual(dist, float("inf"))

    def test_same_source_target(self):
        res = shortest_path(self.graph, self.api_id, self.api_id)
        self.assertEqual(res.path_ids, [self.api_id])
        self.assertEqual(res.total_cost, 0.0)

    def test_unreachable_path(self):
        res = shortest_path(self.graph, self.db_id, self.api_id)  # Reverse direction
        self.assertEqual(res.path_ids, [])
        self.assertEqual(res.total_cost, float("inf"))

    def test_find_paths(self):
        paths = find_paths(self.graph, self.api_id, self.db_id, max_depth=5, max_paths=10)
        self.assertGreaterEqual(len(paths), 1)
        self.assertEqual(paths[0].path_ids, [self.api_id, self.auth_id, self.user_id, self.db_id])

    def test_path_errors(self):
        with self.assertRaises(PathError):
            shortest_path(self.graph, "nonexistent", self.db_id)

        with self.assertRaises(PathError):
            find_paths(self.graph, self.api_id, self.db_id, max_depth=0)


if __name__ == "__main__":
    unittest.main()
