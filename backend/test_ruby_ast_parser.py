import unittest
import tempfile
from pathlib import Path

from analyzers.ruby_ast_parser import parse_ruby_file


class TestRubyASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ruby_file = Path(self.temp_dir.name) / "authenticator.rb"

        ruby_code = """
        require 'json'
        require_relative 'helper'

        module Security
          class Authenticator
            def login(user)
              true
            end

            def self.validate_token(token)
              token.present?
            end
          end
        end
        """
        with open(self.ruby_file, "w", encoding="utf-8") as f:
            f.write(ruby_code)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_ruby_file_success(self):
        report = parse_ruby_file(str(self.ruby_file))

        self.assertEqual(report["file_name"], "authenticator.rb")
        self.assertIn("json", report["imports"])
        self.assertIn("helper", report["imports"])
        self.assertIn("Security", report["classes"])
        self.assertIn("Authenticator", report["classes"])
        self.assertIn("login", report["functions"])
        self.assertIn("validate_token", report["functions"])

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            parse_ruby_file("non_existent.rb")


if __name__ == "__main__":
    unittest.main()
