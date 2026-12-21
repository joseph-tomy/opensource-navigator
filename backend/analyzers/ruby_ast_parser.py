"""
ruby_ast_parser.py

Parses Ruby source code (.rb) to extract structural metadata:
- Imports
- Classes and Modules
- Methods / Functions
"""

import re
from pathlib import Path

from analyzers._comment_stripper import count_code_lines, prepare_code


def parse_ruby_file(file_path: str) -> dict:
    """
    Parse a Ruby file and extract imports, classes/modules, methods, and LOC metadata.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(path, "r", encoding="utf-8", errors="ignore") as file:
        code = file.read()

    no_comments, code_clean = prepare_code(code, style="ruby")

    report = {
        "file_name": path.name,
        "imports": [],
        "classes": [],
        "functions": [],
        "metadata": {"lines_of_code": count_code_lines(code)},
    }

    # 1. Extract Imports (comments stripped, strings preserved)
    require_pattern = r'''(?:require|require_relative)\s*\(?\s*['"]([^'"]+)['"]\s*\)?'''
    for match in re.finditer(require_pattern, no_comments):
        lib_name = match.group(1)
        if lib_name not in report["imports"]:
            report["imports"].append(lib_name)

    # 2. Extract Classes & Modules (comments and strings stripped)
    type_pattern = r'''(?:class|module)\s+([A-Z][A-Za-z0-9_:]*)'''
    for match in re.finditer(type_pattern, code_clean):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # 3. Extract Methods / Functions (comments and strings stripped)
    def_pattern = r'''def\s+(?:self\.)?([A-Za-z0-9_!?]+)'''
    for match in re.finditer(def_pattern, code_clean):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
