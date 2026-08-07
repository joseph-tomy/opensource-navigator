"""
test_ir.py

Unit test suite for the Intermediate Representation (IR) layer.
Tests IR models, multi-language parser conversion (Python, Java, JS, TS, Go, PHP, Ruby),
serialization (dict and JSON), and validation.
"""

import json
from pathlib import Path
import tempfile
import unittest

from ir.converter import convert_repo_to_ir, convert_to_ir
from ir.models import (
    CallIR,
    ClassIR,
    FileIR,
    FunctionIR,
    ImportIR,
    InterfaceIR,
    MetadataIR,
    MethodIR,
    RepositoryIR,
    SymbolIR,
    Visibility,
)
from ir.serializer import ir_from_dict, ir_to_dict, ir_to_json
from ir.validators import (
    InvalidTypeValidationError,
    IRValidationError,
    MissingFieldValidationError,
    validate_file_ir,
    validate_repository_ir,
)


class TestIRLayer(unittest.TestCase):

    def test_python_conversion(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            py_file = tmp_path / "auth.py"
            py_file.write_text("import os\nclass AuthService:\n    def login(): pass", encoding="utf-8")

            raw_python_report = {
                "file_name": "auth.py",
                "imports": ["os"],
                "classes": [{"name": "AuthService", "methods": [{"name": "login", "visibility": "public"}]}],
                "functions": ["authenticate_token"],
            }

            file_ir, symbols = convert_to_ir(raw_python_report, str(py_file), repo_root=str(tmp_path))

            self.assertIsInstance(file_ir, FileIR)
            self.assertEqual(file_ir.language, "Python")
            self.assertEqual(file_ir.relative_path, "auth.py")
            self.assertEqual(len(file_ir.imports), 1)
            self.assertEqual(file_ir.imports[0].module, "os")
            self.assertEqual(len(file_ir.classes), 1)
            self.assertEqual(file_ir.classes[0].name, "AuthService")
            self.assertEqual(file_ir.classes[0].qualified_name, "auth.AuthService")
            self.assertEqual(len(file_ir.functions), 1)
            self.assertEqual(file_ir.functions[0].name, "authenticate_token")

            # Symbol table checks
            self.assertEqual(len(symbols), 3)  # AuthService class, login method, authenticate_token function
            qnames = [s.qualified_name for s in symbols]
            self.assertIn("auth.AuthService", qnames)
            self.assertIn("auth.AuthService.login", qnames)
            self.assertIn("auth.authenticate_token", qnames)

    def test_java_conversion(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            java_file = tmp_path / "UserService.java"
            java_file.write_text("package com.app;\nimport java.util.List;", encoding="utf-8")

            raw_java_report = {
                "file_name": "UserService.java",
                "imports": ["java.util.List"],
                "classes": ["UserService"],
                "interfaces": ["IUserService"],
                "functions": ["getUserById"],
            }

            file_ir, symbols = convert_to_ir(raw_java_report, str(java_file), repo_root=str(tmp_path))

            self.assertEqual(file_ir.language, "Java")
            self.assertEqual(file_ir.classes[0].name, "UserService")
            self.assertEqual(file_ir.interfaces[0].name, "IUserService")
            self.assertEqual(file_ir.functions[0].name, "getUserById")

    def test_js_ts_go_php_ruby_conversion(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            js_file = tmp_path / "app.js"
            js_file.write_text("import express from 'express';", encoding="utf-8")

            ts_file = tmp_path / "types.ts"
            ts_file.write_text("export interface User {}", encoding="utf-8")

            go_file = tmp_path / "main.go"
            go_file.write_text("package main", encoding="utf-8")

            php_file = tmp_path / "index.php"
            php_file.write_text("<?php echo 'hi';", encoding="utf-8")

            rb_file = tmp_path / "model.rb"
            rb_file.write_text("class User; end", encoding="utf-8")

            parsed_files = [
                (str(js_file), {"file_name": "app.js", "imports": ["express"], "functions": ["main"]}),
                (str(ts_file), {"file_name": "types.ts", "interfaces": ["User"]}),
                (str(go_file), {"file_name": "main.go", "functions": ["main"]}),
                (str(php_file), {"file_name": "index.php", "functions": ["render"]}),
                (str(rb_file), {"file_name": "model.rb", "classes": ["User"]}),
            ]

            repo_ir = convert_repo_to_ir(parsed_files, "MultiLangRepo", str(tmp_path))

            self.assertIsInstance(repo_ir, RepositoryIR)
            self.assertEqual(len(repo_ir.files), 5)
            self.assertEqual(repo_ir.language_summary["JavaScript"], 1)
            self.assertEqual(repo_ir.language_summary["TypeScript"], 1)
            self.assertEqual(repo_ir.language_summary["Go"], 1)
            self.assertEqual(repo_ir.language_summary["PHP"], 1)
            self.assertEqual(repo_ir.language_summary["Ruby"], 1)

    def test_serialization(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            py_file = tmp_path / "test.py"
            py_file.write_text("print('hello')", encoding="utf-8")

            file_ir, symbols = convert_to_ir({"file_name": "test.py", "functions": ["hello"]}, str(py_file), repo_root=str(tmp_path))
            repo_ir = RepositoryIR(
                id="repo_123",
                repository_name="TestRepo",
                repository_path=str(tmp_path),
                files=[file_ir],
                symbols=symbols,
            )

            # 1. ir_to_dict
            dict_repr = ir_to_dict(repo_ir)
            self.assertIsInstance(dict_repr, dict)
            self.assertEqual(dict_repr["repository_name"], "TestRepo")
            self.assertEqual(dict_repr["files"][0]["functions"][0]["visibility"], "public")

            # 2. ir_to_json
            json_repr = ir_to_json(repo_ir)
            self.assertIsInstance(json_repr, str)
            parsed_json = json.loads(json_repr)
            self.assertEqual(parsed_json["id"], "repo_123")

            # 3. ir_from_dict
            reconstructed_ir = ir_from_dict(dict_repr)
            self.assertEqual(reconstructed_ir.repository_name, repo_ir.repository_name)
            self.assertEqual(len(reconstructed_ir.files), 1)
            self.assertEqual(reconstructed_ir.files[0].functions[0].visibility, Visibility.PUBLIC)

    def test_validation_success(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            py_file = tmp_path / "valid.py"
            py_file.write_text("pass", encoding="utf-8")

            file_ir, _ = convert_to_ir({"file_name": "valid.py"}, str(py_file), repo_root=str(tmp_path))
            # Should not raise exception
            validate_file_ir(file_ir)

    def test_validation_failure(self):
        invalid_file_ir = FileIR(
            id="",  # Empty ID should fail validation
            path="valid.py",
            relative_path="valid.py",
            name="valid.py",
            extension=".py",
            language="Python",
        )

        with self.assertRaises(MissingFieldValidationError):
            validate_file_ir(invalid_file_ir)


if __name__ == "__main__":
    unittest.main()
