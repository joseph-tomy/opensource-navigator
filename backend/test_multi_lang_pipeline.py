import unittest
import tempfile
from pathlib import Path

from analyzers.import_analyzer import analyze_dependencies
from analyzers.dependency_resolver import resolve_dependencies
from analyzers.complexity_analyzer import analyze_complexity
from analyzers.issue_analyzer import analyze_issue
from ranking.ranking_engine import rank_repository


class TestMultiLangPipeline(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp_dir.name)

        # 1. Create Python file
        (self.repo / "auth.py").write_text(
            "import os\nclass Authenticator:\n    def login(self):\n        pass\n",
            encoding="utf-8"
        )

        # 2. Create JS file that imports auth
        (self.repo / "userController.js").write_text(
            "import { Authenticator } from './auth';\nclass UserController {}\nfunction loginUser() {}\n",
            encoding="utf-8"
        )

        # 3. Create TS file
        (self.repo / "authService.ts").write_text(
            "import { loginUser } from './userController';\nexport class AuthService {\n  async login() {}\n}\n",
            encoding="utf-8"
        )

        # 4. Create Java file
        (self.repo / "UserAuth.java").write_text(
            "import java.util.List;\npublic class UserAuth {\n    public void login() {}\n}\n",
            encoding="utf-8"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_import_analyzer_all_languages(self):
        report = analyze_dependencies(str(self.repo))
        self.assertIn("auth.py", report)
        self.assertIn("userController.js", report)
        self.assertIn("authService.ts", report)
        self.assertIn("UserAuth.java", report)

    def test_dependency_resolver_all_languages(self):
        report = resolve_dependencies(str(self.repo))
        self.assertIn("userController.js", report)
        # userController imports ./auth which maps to auth.py
        self.assertIn("auth.py", report["userController.js"]["local_dependencies"])

    def test_complexity_analyzer_all_languages(self):
        report = analyze_complexity(str(self.repo))
        self.assertIn("auth.py", report)
        self.assertIn("userController.js", report)
        self.assertIn("authService.ts", report)
        self.assertIn("UserAuth.java", report)

    def test_ranking_engine_all_languages(self):
        ranking = rank_repository(str(self.repo), "login user auth")
        ranked_files = [item["file"] for item in ranking]
        self.assertTrue(len(ranked_files) >= 4)


if __name__ == "__main__":
    unittest.main()
