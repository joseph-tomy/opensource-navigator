import unittest
import tempfile
from pathlib import Path

from analyzers.php_ast_parser import parse_php_file


class TestPHPASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.php_file = Path(self.temp_dir.name) / "UserService.php"

        php_code = """<?php
        namespace App\\Services;

        use App\\Models\\User;
        require_once 'config.php';

        interface UserInterface {
            public function getUser();
        }

        class UserService implements UserInterface {
            public function getUser() {
                return new User();
            }

            public static function logAction($msg) {
                echo $msg;
            }
        }
        """
        with open(self.php_file, "w", encoding="utf-8") as f:
            f.write(php_code)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_php_file_success(self):
        report = parse_php_file(str(self.php_file))

        self.assertEqual(report["file_name"], "UserService.php")
        self.assertIn("App\\Models\\User", report["imports"])
        self.assertIn("config.php", report["imports"])
        self.assertIn("UserInterface", report["classes"])
        self.assertIn("UserService", report["classes"])
        self.assertIn("getUser", report["functions"])
        self.assertIn("logAction", report["functions"])

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            parse_php_file("non_existent.php")


if __name__ == "__main__":
    unittest.main()
