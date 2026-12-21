"""
test_algorithms.py

Unit tests for specialized integration algorithms: Subgraph Extraction,
Call Graph Traversal, Dependency Traversal, and GraphRAG Context Expansion.
"""

from pathlib import Path
import tempfile
import unittest

from graph.algorithms import (
    ContextNodeResult,
    GraphAlgorithmError,
    call_graph_traversal,
    dependency_traversal,
    extract_subgraph,
    get_callees,
    get_callers,
    get_relevant_context_nodes,
)
from graph.graph import RepositoryGraph
from graph.graph_builder import build_repository_graph
from ir.converter import convert_repo_to_ir
from ir.models import CallIR, FunctionIR


class TestGraphAlgorithmsIntegration(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        f1 = tmp_path / "main.py"
        f1.write_text("import auth\ndef run(): pass", encoding="utf-8")

        f2 = tmp_path / "auth.py"
        f2.write_text("import db\ndef login(): pass", encoding="utf-8")

        f3 = tmp_path / "db.py"
        f3.write_text("def query(): pass", encoding="utf-8")

        parsed_files = [
            (str(f1), {"file_name": "main.py", "imports": ["auth"], "functions": ["run"]}),
            (str(f2), {"file_name": "auth.py", "imports": ["db"], "functions": ["login"]}),
            (str(f3), {"file_name": "db.py", "functions": ["query"]}),
        ]

        repo_ir = convert_repo_to_ir(parsed_files, "AlgoTestRepo", str(tmp_path))

        # Wire function call: run -> login, login -> query
        fn_run = repo_ir.files[0].functions[0]
        fn_login = repo_ir.files[1].functions[0]
        fn_query = repo_ir.files[2].functions[0]

        fn_run.calls.append(CallIR(id="c1", caller="run", callee="login", callee_id=fn_login.id))
        fn_login.calls.append(CallIR(id="c2", caller="login", callee="query", callee_id=fn_query.id))

        self.graph = build_repository_graph(repo_ir)

        self.main_file_id = repo_ir.files[0].id
        self.auth_file_id = repo_ir.files[1].id
        self.db_file_id = repo_ir.files[2].id

        self.run_fn_id = fn_run.id
        self.login_fn_id = fn_login.id
        self.query_fn_id = fn_query.id

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_extract_subgraph(self):
        sub = extract_subgraph(self.graph, self.main_file_id, max_depth=1, max_nodes=10)
        self.assertIsInstance(sub, RepositoryGraph)
        self.assertGreater(sub.node_count(), 0)
        self.assertTrue(sub.contains_node(self.main_file_id))

    def test_call_graph(self):
        callees = get_callees(self.graph, self.run_fn_id)
        callee_ids = [c.id for c in callees]
        self.assertIn(self.login_fn_id, callee_ids)

        callers = get_callers(self.graph, self.login_fn_id)
        caller_ids = [c.id for c in callers]
        self.assertIn(self.run_fn_id, caller_ids)

        # Forward traversal
        fw_res = call_graph_traversal(self.graph, self.run_fn_id, direction="forward", max_depth=3)
        self.assertIn(self.login_fn_id, fw_res.visited_ids)

        # Reverse traversal
        rv_res = call_graph_traversal(self.graph, self.query_fn_id, direction="reverse", max_depth=3)
        self.assertIn(self.login_fn_id, rv_res.visited_ids)

    def test_dependency_traversal(self):
        fw_dep = dependency_traversal(self.graph, self.main_file_id, direction="forward", max_depth=2)
        self.assertIn(self.auth_file_id, fw_dep.visited_ids)

        rv_dep = dependency_traversal(self.graph, self.db_file_id, direction="reverse", max_depth=2)
        self.assertIn(self.auth_file_id, rv_dep.visited_ids)

    def test_graphrag_context_expansion(self):
        # Seed node = run function
        context_nodes = get_relevant_context_nodes(
            self.graph,
            seed_node_ids=[self.run_fn_id],
            max_nodes=10,
            max_depth=2,
        )
        self.assertIsInstance(context_nodes, list)
        self.assertGreater(len(context_nodes), 0)

        # First node should be SEED
        self.assertEqual(context_nodes[0].node_id, self.run_fn_id)
        self.assertEqual(context_nodes[0].relationship, "SEED")
        self.assertEqual(context_nodes[0].score, 1.0)

        # Neighbor nodes should be expanded
        node_ids = [c.node_id for c in context_nodes]
        self.assertIn(self.login_fn_id, node_ids)

    def test_algorithm_errors(self):
        with self.assertRaises(GraphAlgorithmError):
            extract_subgraph(self.graph, "nonexistent")

        with self.assertRaises(GraphAlgorithmError):
            call_graph_traversal(self.graph, self.run_fn_id, direction="invalid_dir")


if __name__ == "__main__":
    unittest.main()
