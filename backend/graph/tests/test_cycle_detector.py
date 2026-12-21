"""
test_cycle_detector.py

Unit tests for Cycle Detection algorithms (has_cycle and find_cycles).
"""

from pathlib import Path
import tempfile
import unittest

from graph.cycle_detector import CycleAnalysisReport, CycleDetectorError, find_cycles, has_cycle
from graph.graph import RepositoryGraph
from graph.graph_builder import build_repository_graph
from ir.converter import convert_repo_to_ir


class TestCycleDetector(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp_dir.name)

        # Circular import: A -> B -> C -> A
        f1 = tmp_path / "A.py"
        f1.write_text("import B", encoding="utf-8")

        f2 = tmp_path / "B.py"
        f2.write_text("import C", encoding="utf-8")

        f3 = tmp_path / "C.py"
        f3.write_text("import A", encoding="utf-8")

        # Independent file: D.py -> E.py (no cycle)
        f4 = tmp_path / "D.py"
        f4.write_text("import E", encoding="utf-8")

        f5 = tmp_path / "E.py"
        f5.write_text("pass", encoding="utf-8")

        parsed_files = [
            (str(f1), {"file_name": "A.py", "imports": ["B"]}),
            (str(f2), {"file_name": "B.py", "imports": ["C"]}),
            (str(f3), {"file_name": "C.py", "imports": ["A"]}),
            (str(f4), {"file_name": "D.py", "imports": ["E"]}),
            (str(f5), {"file_name": "E.py"}),
        ]

        repo_ir = convert_repo_to_ir(parsed_files, "CycleTestRepo", str(tmp_path))
        self.graph = build_repository_graph(repo_ir)

        self.a_id = repo_ir.files[0].id
        self.b_id = repo_ir.files[1].id
        self.c_id = repo_ir.files[2].id

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_has_cycle(self):
        self.assertTrue(has_cycle(self.graph))

    def test_find_cycles(self):
        report = find_cycles(self.graph, max_cycles=10)
        self.assertIsInstance(report, CycleAnalysisReport)
        self.assertTrue(report.has_cycle)
        self.assertGreaterEqual(report.total_cycles_found, 1)

        # Check cycle nodes contain A, B, C
        cycle_ids = report.cycles[0].cycle_ids
        self.assertIn(self.a_id, cycle_ids)
        self.assertIn(self.b_id, cycle_ids)
        self.assertIn(self.c_id, cycle_ids)

    def test_no_cycle(self):
        with tempfile.TemporaryDirectory() as acyclic_tmp:
            tmp_path = Path(acyclic_tmp)
            f1 = tmp_path / "X.py"
            f1.write_text("import Y", encoding="utf-8")
            f2 = tmp_path / "Y.py"
            f2.write_text("pass", encoding="utf-8")

            parsed = [
                (str(f1), {"file_name": "X.py", "imports": ["Y"]}),
                (str(f2), {"file_name": "Y.py"}),
            ]
            acyclic_ir = convert_repo_to_ir(parsed, "AcyclicRepo", str(tmp_path))
            acyclic_graph = build_repository_graph(acyclic_ir)

            self.assertFalse(has_cycle(acyclic_graph))
            report = find_cycles(acyclic_graph)
            self.assertFalse(report.has_cycle)
            self.assertEqual(report.total_cycles_found, 0)

    def test_cycle_detector_errors(self):
        with self.assertRaises(CycleDetectorError):
            find_cycles(self.graph, max_cycles=0)


if __name__ == "__main__":
    unittest.main()
