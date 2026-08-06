import unittest
import tempfile
from pathlib import Path

from analyzers.go_ast_parser import parse_go_file


class TestGoASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.go_file = Path(self.temp_dir.name) / "main.go"

        go_code = """
        package main

        import (
            "fmt"
            "net/http"
        )

        type User struct {
            ID   int
            Name string
        }

        type Repository interface {
            Save(u *User) error
        }

        func (u *User) GetName() string {
            return u.Name
        }

        func MainHandler(w http.ResponseWriter, r *http.Request) {
            fmt.Println("Handling request")
        }
        """
        with open(self.go_file, "w", encoding="utf-8") as f:
            f.write(go_code)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_go_file_success(self):
        report = parse_go_file(str(self.go_file))

        self.assertEqual(report["file_name"], "main.go")
        self.assertIn("fmt", report["imports"])
        self.assertIn("net/http", report["imports"])
        self.assertIn("User", report["classes"])
        self.assertIn("Repository", report["classes"])
        self.assertIn("GetName", report["functions"])
        self.assertIn("MainHandler", report["functions"])

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            parse_go_file("non_existent.go")


if __name__ == "__main__":
    unittest.main()
