"""
test_issue_analyzer.py

Unit tests for the IR-based Issue Analyzer.
"""

import tempfile
import unittest
from pathlib import Path

from analyzers.issue_analyzer import (
    IssueAnalysisError,
    IssueMatchReport,
    analyze,
)
from ir.converter import convert_repo_to_ir
from ir.models import (
    ClassIR,
    CommentIR,
    FileIR,
    FunctionIR,
    MethodIR,
    RepositoryIR,
)


class TestIssueAnalyzer(unittest.TestCase):

    def test_issue_analyzer_with_repository_ir(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            f1 = tmp_path / "auth.py"
            f1.write_text("def authenticate_user(): pass", encoding="utf-8")

            f2 = tmp_path / "payment.py"
            f2.write_text("class PaymentGateway:\n    def process_card(): pass", encoding="utf-8")

            parsed_files = [
                (str(f1), {"file_name": "auth.py", "functions": ["authenticate_user"]}),
                (str(f2), {"file_name": "payment.py", "classes": [{"name": "PaymentGateway", "methods": ["process_card"]}]}),
            ]

            repo_ir = convert_repo_to_ir(parsed_files, "IssueRepo", str(tmp_path))

            # Query for authentication issue
            report = analyze(repo_ir, "Bug in authenticate_user token verification")

            self.assertIsInstance(report, IssueMatchReport)
            self.assertEqual(report.repository_name, "IssueRepo")
            self.assertGreater(report.total_matches, 0)
            self.assertEqual(report.top_matched_files[0].file_path, "auth.py")
            self.assertIn("authenticate_user", report.top_matched_symbols[0].symbol_name)

    def test_issue_analyzer_empty_issue_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            f1 = tmp_path / "auth.py"
            f1.write_text("pass", encoding="utf-8")

            repo_ir = convert_repo_to_ir([(str(f1), {"file_name": "auth.py"})], "Repo", str(tmp_path))

            with self.assertRaises(IssueAnalysisError):
                analyze(repo_ir, "")

    def test_issue_analyzer_validation_error(self):
        with self.assertRaises(IssueAnalysisError):
            analyze("not_a_repository_ir", "query")  # type: ignore


if __name__ == "__main__":
    unittest.main()