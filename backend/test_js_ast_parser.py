import unittest
import tempfile
import os
from pathlib import Path
from analyzers.js_ast_parser import parse_js_file


class TestJSASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.js_file = Path(self.temp_dir.name) / "sample.js"
        
        js_code = """
        import { useState, useEffect } from 'react';
        import axios from 'axios';
        const config = require('./config');

        class UserDashboard extends Component {
            render() {
                return null;
            }
        }

        function calculateScore(items) {
            return items.length;
        }

        const handleAuth = async (token) => {
            console.log(token);
        };
        """
        with open(self.js_file, "w", encoding="utf-8") as f:
            f.write(js_code)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_js_file_success(self):
        report = parse_js_file(str(self.js_file))
        
        self.assertEqual(report["file_name"], "sample.js")
        self.assertIn("react", report["imports"])
        self.assertIn("axios", report["imports"])
        self.assertIn("./config", report["imports"])
        self.assertIn("UserDashboard", report["classes"])
        self.assertIn("calculateScore", report["functions"])
        self.assertIn("handleAuth", report["functions"])

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            parse_js_file("non_existent.js")


if __name__ == "__main__":
    unittest.main()
