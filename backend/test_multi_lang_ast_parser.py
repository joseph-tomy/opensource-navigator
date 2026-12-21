import unittest
import tempfile
from pathlib import Path
from analyzers.multi_lang_ast_parser import parse_file


class TestMultiLangASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_python(self):
        py_file = Path(self.temp_dir.name) / "test.py"
        py_file.write_text("import os\nclass PyClass:\n    pass\ndef py_func():\n    pass\n", encoding="utf-8")
        
        report = parse_file(str(py_file))
        self.assertEqual(report["file_name"], "test.py")
        self.assertIn("os", report["imports"])
        class_names = [c["name"] if isinstance(c, dict) else c for c in report["classes"]]
        func_names = [f["name"] if isinstance(f, dict) else f for f in report["functions"]]
        self.assertIn("PyClass", class_names)
        self.assertIn("py_func", func_names)

    def test_parse_jsx_and_tsx(self):
        jsx_file = Path(self.temp_dir.name) / "Widget.jsx"
        jsx_file.write_text("import React from 'react';\nexport function Widget() { return null; }\n", encoding="utf-8")
        jsx_report = parse_file(str(jsx_file))
        self.assertIn("react", jsx_report["imports"])
        self.assertIn("Widget", jsx_report["functions"])

        tsx_file = Path(self.temp_dir.name) / "Page.tsx"
        tsx_file.write_text("import React from 'react';\nexport const Page = () => null;\n", encoding="utf-8")
        tsx_report = parse_file(str(tsx_file))
        self.assertIn("react", tsx_report["imports"])
        self.assertIn("Page", tsx_report["functions"])

    def test_parse_javascript(self):
        js_file = Path(self.temp_dir.name) / "test.js"
        js_file.write_text("import fs from 'fs';\nclass JSClass {}\nfunction jsFunc() {}\n", encoding="utf-8")
        
        report = parse_file(str(js_file))
        self.assertEqual(report["file_name"], "test.js")
        self.assertIn("fs", report["imports"])
        self.assertIn("JSClass", report["classes"])
        self.assertIn("jsFunc", report["functions"])

    def test_parse_typescript(self):
        ts_file = Path(self.temp_dir.name) / "test.ts"
        ts_file.write_text("import path from 'path';\ninterface TSInterface {}\nfunction tsFunc() {}\n", encoding="utf-8")
        
        report = parse_file(str(ts_file))
        self.assertEqual(report["file_name"], "test.ts")
        self.assertIn("path", report["imports"])
        self.assertIn("TSInterface", report["classes"])
        self.assertIn("tsFunc", report["functions"])

    def test_parse_java(self):
        java_file = Path(self.temp_dir.name) / "Test.java"
        java_file.write_text("import java.io.*;\npublic class Test {\n    public void javaMethod() {}\n}\n", encoding="utf-8")
        
        report = parse_file(str(java_file))
        self.assertEqual(report["file_name"], "Test.java")
        self.assertIn("java.io.*", report["imports"])
        self.assertIn("Test", report["classes"])
        self.assertIn("javaMethod", report["functions"])

    def test_parse_go(self):
        go_file = Path(self.temp_dir.name) / "test.go"
        go_file.write_text("package main\nimport \"fmt\"\ntype GoStruct struct{}\nfunc goFunc() {}\n", encoding="utf-8")
        
        report = parse_file(str(go_file))
        self.assertEqual(report["file_name"], "test.go")
        self.assertIn("fmt", report["imports"])
        self.assertIn("GoStruct", report["classes"])
        self.assertIn("goFunc", report["functions"])

    def test_parse_php(self):
        php_file = Path(self.temp_dir.name) / "test.php"
        php_file.write_text("<?php\nuse App\\Model;\nclass PHPClass {}\nfunction phpFunc() {}\n", encoding="utf-8")
        
        report = parse_file(str(php_file))
        self.assertEqual(report["file_name"], "test.php")
        self.assertIn("App\\Model", report["imports"])
        self.assertIn("PHPClass", report["classes"])
        self.assertIn("phpFunc", report["functions"])

    def test_parse_ruby(self):
        rb_file = Path(self.temp_dir.name) / "test.rb"
        rb_file.write_text("require 'json'\nclass RubyClass\ndef ruby_func\nend\nend\n", encoding="utf-8")
        
        report = parse_file(str(rb_file))
        self.assertEqual(report["file_name"], "test.rb")
        self.assertIn("json", report["imports"])
        self.assertIn("RubyClass", report["classes"])
        self.assertIn("ruby_func", report["functions"])

    def test_unsupported_extension(self):
        txt_file = Path(self.temp_dir.name) / "notes.txt"
        txt_file.write_text("just text", encoding="utf-8")
        
        with self.assertRaises(ValueError):
            parse_file(str(txt_file))


if __name__ == "__main__":
    unittest.main()
