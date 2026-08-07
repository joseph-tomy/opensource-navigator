"""
test_complexity_analyzer.py

Unit tests for the IR-based Complexity Analyzer.
"""

import tempfile
import unittest
from pathlib import Path

from analyzers.complexity_analyzer import (
    ComplexityAnalysisError,
    ComplexityReport,
    analyze,
)
from ir.converter import convert_repo_to_ir
from ir.models import (
    ClassIR,
    FileIR,
    FunctionIR,
    MethodIR,
    ParameterIR,
    RepositoryIR,
)


class TestComplexityAnalyzer(unittest.TestCase):

    def test_complexity_analyzer_with_repository_ir(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            f1 = tmp_path / "auth.py"
            f1.write_text("def login(user, pwd):\n    pass\n", encoding="utf-8")

            parsed_files = [
                (str(f1), {"file_name": "auth.py", "functions": ["login"]}),
            ]

            repo_ir = convert_repo_to_ir(parsed_files, "CompRepo", str(tmp_path))

            # Populate parameters & line span on FunctionIR
            func = repo_ir.files[0].functions[0]
            func.parameters = [ParameterIR(name="user"), ParameterIR(name="pwd")]
            func.start_line = 1
            func.end_line = 10

            report = analyze(repo_ir)

            self.assertIsInstance(report, ComplexityReport)
            self.assertEqual(report.repository_name, "CompRepo")
            self.assertEqual(report.total_functions, 1)
            self.assertEqual(report.overall_avg_parameters, 2.0)
            self.assertEqual(report.overall_avg_function_length, 10.0)

            # Check that complexity was attached back to FunctionIR
            self.assertIsNotNone(func.complexity)
            self.assertGreaterEqual(func.complexity, 1)

    def test_complexity_analyzer_validation_error(self):
        with self.assertRaises(ComplexityAnalysisError):
            analyze("not_a_repository_ir")  # type: ignore


if __name__ == "__main__":
    unittest.main()