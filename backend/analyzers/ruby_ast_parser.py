"""
ruby_ast_parser.py

Parses Ruby source code (.rb) to extract structural metadata:
- Imports
- Classes and Modules
- Methods / Functions
"""

import re
from pathlib import Path


def parse_ruby_file(file_path: str) -> dict:
    """
    Parse a Ruby file and extract imports, classes/modules, and methods.

    Args:
        file_path (str): Path to the Ruby file.

    Returns:
        dict: Standardized AST report matching Python's AST parser output.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(path, "r", encoding="utf-8", errors="ignore") as file:
        code = file.read()

    report = {
        "file_name": path.name,
        "imports": [],
        "classes": [],
        "functions": []
    }

    # ----------------------------------------------------
    # 1. Extract Imports
    # ----------------------------------------------------
    # Matches: require 'lib' OR require_relative 'lib'
    require_pattern = r'''(?:require|require_relative)\s*\(?\s*['"]([^'"]+)['"]\s*\)?'''
    for match in re.finditer(require_pattern, code):
        lib_name = match.group(1)
        if lib_name not in report["imports"]:
            report["imports"].append(lib_name)

    # ----------------------------------------------------
    # 2. Extract Classes & Modules
    # ----------------------------------------------------
    # Matches: class ClassName [< Parent] OR module ModuleName
    type_pattern = r'''(?:class|module)\s+([A-Z][A-Za-z0-9_:]*)'''
    for match in re.finditer(type_pattern, code):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # ----------------------------------------------------
    # 3. Extract Methods / Functions
    # ----------------------------------------------------
    # Matches: def method_name OR def self.method_name
    def_pattern = r'''def\s+(?:self\.)?([A-Za-z0-9_!?]+)'''
    for match in re.finditer(def_pattern, code):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
