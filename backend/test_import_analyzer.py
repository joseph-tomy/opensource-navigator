"""
test_import_analyzer.py

Unit tests for the IR-based Import Analyzer.
"""

import tempfile
import unittest
from pathlib import Path

from analyzers.import_analyzer import (
    ImportAnalysisError,
    ImportAnalysisReport,
    analyze,
    analyze_file_imports,
)
from ir.converter import convert_repo_to_ir, convert_to_ir
from ir.models import FileIR, ImportIR, RepositoryIR


class TestImportAnalyzer(unittest.TestCase):

    def test_import_analyzer_with_repository_ir(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            f1 = tmp_path / "auth.py"
            f1.write_text("import os\nimport sys\nimport os", encoding="utf-8")

            f2 = tmp_path / "UserService.java"
            f2.write_text("import java.util.List;\nimport java.util.Map;", encoding="utf-8")

            parsed_files = [
                (str(f1), {"file_name": "auth.py", "imports": ["os", "sys", "os"]}),
                (str(f2), {"file_name": "UserService.java", "imports": ["java.util.List", "java.util.Map"]}),
            ]

            repo_ir = convert_repo_to_ir(parsed_files, "TestRepo", str(tmp_path))

            report = analyze(repo_ir)

            self.assertIsInstance(report, ImportAnalysisReport)
            self.assertEqual(report.repository_name, "TestRepo")
            self.assertEqual(report.total_imports, 5)
            self.assertEqual(report.total_unique_modules, 4)  # os, sys, java.util.List, java.util.Map
            self.assertEqual(report.total_duplicate_imports, 1)  # os in auth.py
            self.assertEqual(len(report.file_summaries), 2)
            self.assertEqual(report.language_import_counts["Python"], 3)
            self.assertEqual(report.language_import_counts["Java"], 2)

    def test_import_analyzer_validation_error(self):
        with self.assertRaises(ImportAnalysisError):
            analyze("not_a_repository_ir")  # type: ignore


if __name__ == "__main__":
    unittest.main()