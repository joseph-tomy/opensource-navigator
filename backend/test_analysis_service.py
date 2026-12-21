"""
test_analysis_service.py

Integration and unit test suite for the Analysis Service pipeline.
Verifies the complete 16-stage pipeline against a sample repository.
"""

from pathlib import Path
import tempfile
import unittest

from services.analysis_service import (
    AnalysisPipelineError,
    RepositoryAnalysisResult,
    run_repository_analysis,
)


class TestAnalysisService(unittest.TestCase):

    def setUp(self):
        # Create a sample repository: sample_repo/
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.sample_repo = Path(self.tmp_dir.name) / "sample_repo"
        self.sample_repo.mkdir()

        # app.py -> imports auth
        app_file = self.sample_repo / "app.py"
        app_file.write_text("import auth\n\ndef main():\n    auth.login()\n", encoding="utf-8")

        # auth.py -> imports database
        auth_file = self.sample_repo / "auth.py"
        auth_file.write_text("import database\n\ndef login():\n    database.query()\n", encoding="utf-8")

        # database.py -> standalone
        db_file = self.sample_repo / "database.py"
        db_file.write_text("def query():\n    pass\n", encoding="utf-8")

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_full_pipeline_execution(self):
        result = run_repository_analysis(str(self.sample_repo))

        self.assertIsInstance(result, RepositoryAnalysisResult)
        self.assertEqual(result.repository_name, "sample_repo")
        self.assertEqual(result.total_files_scanned, 3)
        self.assertEqual(result.language_summary.get("Python"), 3)

        # IR assertions
        self.assertIsNotNone(result.ir)
        self.assertEqual(len(result.ir["files"]), 3)  # type: ignore

        # Analyzer assertions
        self.assertIsNotNone(result.import_analysis)
        self.assertEqual(result.import_analysis["total_imports"], 2)  # type: ignore

        self.assertIsNotNone(result.dependency_analysis)
        self.assertGreater(result.dependency_analysis["total_local_dependencies"], 0)  # type: ignore

        self.assertIsNotNone(result.complexity_analysis)
        self.assertEqual(result.complexity_analysis["total_functions"], 3)  # type: ignore

        # Graph assertions
        self.assertIsNotNone(result.graph_statistics)
        self.assertGreater(result.graph_statistics["total_nodes"], 0)  # type: ignore
        self.assertIsNotNone(result.graph)

        # Print concise summary as requested by instructions
        print("\n==================================================")
        print("Repository Analysis Complete")
        print("==================================================")
        print(f"Repository: {result.repository_name}")
        print(f"Languages: {result.language_summary}")
        print(f"Files: {result.total_files_scanned}")
        print(f"Functions: {result.complexity_analysis['total_functions']}")  # type: ignore
        print(f"Local Dependencies: {result.dependency_analysis['total_local_dependencies']}")  # type: ignore
        print(f"Graph Nodes: {result.graph_statistics['total_nodes']}")  # type: ignore
        print(f"Graph Edges: {result.graph_statistics['total_edges']}")  # type: ignore
        print(f"Has Cycles: {result.graph_statistics['has_cycles']}")  # type: ignore
        print("==================================================\n")

    def test_pipeline_with_optional_issue(self):
        result = run_repository_analysis(
            str(self.sample_repo),
            issue_description="Login failed in auth module",
        )

        self.assertIsNotNone(result.issue_analysis)
        self.assertGreater(result.issue_analysis["total_matches"], 0)  # type: ignore
        self.assertIsNotNone(result.ranking)
        self.assertGreater(len(result.ranking), 0)  # type: ignore

    def test_per_file_error_handling(self):
        # Create a malformed python file
        bad_file = self.sample_repo / "corrupted.py"
        bad_file.write_bytes(b"\x80\xFF\xFE invalid bytes syntax")

        result = run_repository_analysis(str(self.sample_repo))

        # Pipeline should complete successfully for the 3 good files
        self.assertGreaterEqual(result.total_files_scanned, 3)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(result.errors[0]["file"], "corrupted.py")
        self.assertEqual(result.errors[0]["stage"], "parsing")

    def test_invalid_repository_path(self):
        with self.assertRaises(AnalysisPipelineError):
            run_repository_analysis("C:\\NonExistent\\Path\\Location")


if __name__ == "__main__":
    unittest.main()
