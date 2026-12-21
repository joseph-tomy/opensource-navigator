"""
php_ast_parser.py

Parses PHP source code (.php) to extract structural metadata:
- Imports
- Classes, Interfaces, and Traits
- Functions and Methods
"""

import re
from pathlib import Path

from analyzers._comment_stripper import (
    count_code_lines,
    prepare_code,
    strip_class_bodies_for_php_use,
)


def parse_php_file(file_path: str) -> dict:
    """
    Parse a PHP file and extract imports, classes/interfaces/traits, functions/methods, and LOC metadata.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(path, "r", encoding="utf-8", errors="ignore") as file:
        code = file.read()

    no_comments, code_clean = prepare_code(code, style="php")
    # Blank out class/trait/interface bodies for `use` matching so trait imports aren't counted as file imports
    use_scope_code = strip_class_bodies_for_php_use(code_clean)

    report = {
        "file_name": path.name,
        "imports": [],
        "classes": [],
        "functions": [],
        "metadata": {"lines_of_code": count_code_lines(code)},
    }

    # 1. Extract Imports
    use_pattern = r'''use\s+([A-Za-z0-9_\\{}]+)\s*(?:as\s+[A-Za-z0-9_$]+)?\s*;'''
    for match in re.finditer(use_pattern, use_scope_code):
        ns = match.group(1).strip()
        if ns not in report["imports"]:
            report["imports"].append(ns)

    include_pattern = r'''(?:require|require_once|include|include_once)\s*\(?\s*['"]([^'"]+)['"]\s*\)?'''
    for match in re.finditer(include_pattern, no_comments):
        inc = match.group(1)
        if inc not in report["imports"]:
            report["imports"].append(inc)

    # 2. Extract Classes, Interfaces & Traits
    class_pattern = r'''(?:abstract\s+|final\s+)?(?:class|interface|trait)\s+([A-Za-z0-9_$]+)'''
    for match in re.finditer(class_pattern, code_clean):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # 3. Extract Functions & Methods
    func_pattern = r'''(?:public|protected|private|static|final|\s)*\s*function\s+([A-Za-z0-9_$]+)\s*\('''
    for match in re.finditer(func_pattern, code_clean):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
