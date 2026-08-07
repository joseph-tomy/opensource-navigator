"""
test_graph.py

Comprehensive unit test suite for the Repository Knowledge Graph system.
Tests graph node/edge operations, building graph from RepositoryIR, queries, statistics,
and JSON serialization.
"""

import json
from pathlib import Path
import tempfile
import unittest

from graph.edge import EdgeType, GraphEdge
from graph.graph import RepositoryGraph
from graph.graph_builder import GraphBuilder, build_repository_graph
from graph.graph_queries import (
    find_callees,
    find_callers,
    find_children,
    find_class,
    find_dependencies,
    find_dependents,
    find_file,
    find_function,
    find_method,
    find_parents,
    search,
)
from graph.graph_serializer import graph_from_dict, graph_to_dict, graph_to_json
from graph.graph_statistics import GraphStatistics, calculate_graph_statistics
from graph.node import GraphNode, NodeType
from ir.converter import convert_repo_to_ir
from ir.models import CallIR, ClassIR, FileIR, FunctionIR, ImportIR, MethodIR, RepositoryIR


class TestRepositoryGraph(unittest.TestCase):

    def setUp(self):
        # Construct sample RepositoryIR for testing
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        f1 = tmp_path / "auth.py"
        f1.write_text("import utils\nclass AuthService:\n    def login(): pass", encoding="utf-8")

        f2 = tmp_path / "utils.py"
        f2.write_text("def make_hash(): pass", encoding="utf-8")

        parsed_files = [
            (
                str(f1),
                {
                    "file_name": "auth.py",
                    "imports": ["utils"],
                    "classes": [{"name": "AuthService", "methods": [{"name": "login", "visibility": "public"}]}],
                },
            ),
            (
                str(f2),
                {
                    "file_name": "utils.py",
                    "functions": ["make_hash"],
                },
            ),
        ]

        self.repo_ir = convert_repo_to_ir(parsed_files, "TestGraphRepo", str(tmp_path))

        # Add a function call from login -> make_hash
        login_method = self.repo_ir.files[0].classes[0].methods[0]
        hash_fn = self.repo_ir.files[1].functions[0]
        login_method.calls.append(CallIR(id="call_1", caller="login", callee="make_hash", callee_id=hash_fn.id))

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_build_repository_graph(self):
        graph = build_repository_graph(self.repo_ir)

        self.assertIsInstance(graph, RepositoryGraph)
        self.assertGreater(graph.node_count(), 0)
        self.assertGreater(graph.edge_count(), 0)

        # Check Repository Node
        repo_node = graph.find_node(self.repo_ir.id)
        self.assertIsNotNone(repo_node)
        self.assertEqual(repo_node.node_type, NodeType.REPOSITORY)

        # Check File Nodes
        files = graph.find_nodes_by_type(NodeType.FILE)
        self.assertEqual(len(files), 2)

        # Check Class & Function Nodes
        classes = graph.find_nodes_by_type(NodeType.CLASS)
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].name, "AuthService")

        funcs = graph.find_nodes_by_type(NodeType.FUNCTION)
        self.assertEqual(len(funcs), 1)
        self.assertEqual(funcs[0].name, "make_hash")

    def test_graph_queries(self):
        graph = build_repository_graph(self.repo_ir)

        # 1. find_class
        matched_classes = find_class(graph, "AuthService")
        self.assertEqual(len(matched_classes), 1)

        # 2. find_file
        matched_files = find_file(graph, "auth.py")
        self.assertEqual(len(matched_files), 1)

        # 3. find_function
        matched_funcs = find_function(graph, "make_hash")
        self.assertEqual(len(matched_funcs), 1)

        # 4. find_dependencies & find_dependents
        auth_file_id = self.repo_ir.files[0].id
        deps = find_dependencies(graph, auth_file_id)
        self.assertGreater(len(deps), 0)

        # 5. find_callers & find_callees
        hash_fn_id = self.repo_ir.files[1].functions[0].id
        callers = find_callers(graph, hash_fn_id)
        self.assertGreater(len(callers), 0)
        self.assertEqual(callers[0].name, "login")

        # 6. search
        search_results = search(graph, "auth")
        self.assertGreater(len(search_results), 0)

    def test_graph_statistics(self):
        graph = build_repository_graph(self.repo_ir)
        stats = calculate_graph_statistics(graph)

        self.assertIsInstance(stats, GraphStatistics)
        self.assertEqual(stats.total_nodes, graph.node_count())
        self.assertEqual(stats.total_edges, graph.edge_count())
        self.assertIn("File", stats.node_distribution)
        self.assertIn("CONTAINS", stats.edge_distribution)
        self.assertGreaterEqual(stats.average_degree, 0.0)

    def test_graph_serialization(self):
        graph = build_repository_graph(self.repo_ir)

        # 1. Standard format
        std_dict = graph_to_dict(graph, format_type="standard")
        self.assertIn("nodes", std_dict)
        self.assertIn("edges", std_dict)
        self.assertIn("statistics", std_dict)

        # 2. React Flow format
        rf_dict = graph_to_dict(graph, format_type="react_flow")
        self.assertIn("nodes", rf_dict)
        self.assertIn("edges", rf_dict)
        self.assertIn("position", rf_dict["nodes"][0])

        # 3. Cytoscape format
        cy_dict = graph_to_dict(graph, format_type="cytoscape")
        self.assertIn("elements", cy_dict)
        self.assertIn("nodes", cy_dict["elements"])

        # 4. JSON output
        json_str = graph_to_json(graph)
        self.assertIsInstance(json_str, str)
        parsed = json.loads(json_str)
        self.assertEqual(parsed["statistics"]["total_nodes"], graph.node_count())

        # 5. graph_from_dict reconstruction
        reconstructed = graph_from_dict(std_dict)
        self.assertEqual(reconstructed.node_count(), graph.node_count())
        self.assertEqual(reconstructed.edge_count(), graph.edge_count())


if __name__ == "__main__":
    unittest.main()
