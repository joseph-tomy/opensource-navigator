import unittest
import tempfile
from pathlib import Path

from services.analysis_service import run_repository_analysis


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

        self.result = run_repository_analysis(str(self.repo), issue_description="login user auth")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_import_analyzer_all_languages(self):
        files = {s["file_path"] for s in self.result.import_analysis["file_summaries"]}
        self.assertIn("auth.py", files)
        self.assertIn("userController.js", files)
        self.assertIn("authService.ts", files)
        self.assertIn("UserAuth.java", files)

    def test_dependency_resolver_all_languages(self):
        summaries = {s["relative_path"]: s for s in self.result.dependency_analysis["file_summaries"]}
        self.assertIn("authService.ts", summaries)
        self.assertIn("userController.js", summaries["authService.ts"]["local_file_dependencies"])

    def test_complexity_analyzer_all_languages(self):
        files = {s["file_path"] for s in self.result.complexity_analysis["file_summaries"]}
        self.assertIn("auth.py", files)
        self.assertIn("userController.js", files)
        self.assertIn("authService.ts", files)
        self.assertIn("UserAuth.java", files)

    def test_ranking_engine_all_languages(self):
        self.assertIsNotNone(self.result.ranking)
        self.assertGreater(len(self.result.ranking), 0)


if __name__ == "__main__":
    unittest.main()
