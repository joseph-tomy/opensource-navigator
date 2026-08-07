"""
test_dependency_resolver.py

Unit tests for the IR-based Dependency Resolver.
"""

import tempfile
import unittest
from pathlib import Path

from analyzers.dependency_resolver import (
    DependencyResolutionError,
    DependencyResolutionReport,
    analyze,
)
from ir.converter import convert_repo_to_ir
from ir.models import (
    CallIR,
    ClassIR,
    FileIR,
    FunctionIR,
    ImportIR,
    RepositoryIR,
)


class TestDependencyResolver(unittest.TestCase):

    def test_dependency_resolver_with_repository_ir(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            f1 = tmp_path / "auth.py"
            f1.write_text("import utils", encoding="utf-8")

            f2 = tmp_path / "utils.py"
            f2.write_text("import requests", encoding="utf-8")

            parsed_files = [
                (str(f1), {"file_name": "auth.py", "imports": ["utils"], "functions": ["login"]}),
                (str(f2), {"file_name": "utils.py", "imports": ["requests"], "functions": ["make_request"]}),
            ]

            repo_ir = convert_repo_to_ir(parsed_files, "DepRepo", str(tmp_path))

            # Add a class inheritance & function call to verify deep resolution
            f1_ir = repo_ir.files[0]
            f1_ir.classes.append(
                ClassIR(
                    id="class_auth_service",
                    name="AuthService",
                    qualified_name="auth.AuthService",
                    parent_file="auth.py",
                    base_classes=["BaseService"],
                    implemented_interfaces=["IAuth"],
                )
            )

            report = analyze(repo_ir)

            self.assertIsInstance(report, DependencyResolutionReport)
            self.assertEqual(report.repository_name, "DepRepo")
            self.assertEqual(report.total_local_dependencies, 1)  # auth.py -> utils.py
            self.assertEqual(report.total_external_dependencies, 1)  # utils.py -> requests
            self.assertEqual(report.total_class_dependencies, 2)  # BaseService, IAuth

            # Verify edge types
            edge_types = [e.dependency_type for e in report.edges]
            self.assertIn("import_local", edge_types)
            self.assertIn("import_external", edge_types)
            self.assertIn("inherits_class", edge_types)
            self.assertIn("implements_interface", edge_types)

    def test_dependency_resolver_validation_error(self):
        with self.assertRaises(DependencyResolutionError):
            analyze("not_a_repository_ir")  # type: ignore


if __name__ == "__main__":
    unittest.main()