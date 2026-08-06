import unittest
import tempfile
from pathlib import Path
from analyzers.java_ast_parser import parse_java_file


class TestJavaASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.java_file = Path(self.temp_dir.name) / "UserService.java"

        java_code = """
        package com.example.service;

        import java.util.List;
        import java.util.Optional;
        import static org.junit.Assert.assertEquals;

        public class UserService {
            private String name;

            public UserService(String name) {
                this.name = name;
            }

            public Optional<User> findUserById(String id) {
                return Optional.empty();
            }

            private static void logActivity(String msg) {
                System.out.println(msg);
            }
        }
        """
        with open(self.java_file, "w", encoding="utf-8") as f:
            f.write(java_code)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_java_file_success(self):
        report = parse_java_file(str(self.java_file))

        self.assertEqual(report["file_name"], "UserService.java")
        self.assertIn("java.util.List", report["imports"])
        self.assertIn("java.util.Optional", report["imports"])
        self.assertIn("org.junit.Assert.assertEquals", report["imports"])
        self.assertIn("UserService", report["classes"])
        self.assertIn("findUserById", report["functions"])
        self.assertIn("logActivity", report["functions"])

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            parse_java_file("non_existent.java")


if __name__ == "__main__":
    unittest.main()
