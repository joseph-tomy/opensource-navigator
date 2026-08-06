"""
php_ast_parser.py

Parses PHP source code (.php) to extract structural metadata:
- Imports
- Classes, Interfaces, and Traits
- Functions and Methods
"""

import re
from pathlib import Path


def parse_php_file(file_path: str) -> dict:
    """
    Parse a PHP file and extract imports, classes/interfaces/traits, and functions/methods.

    Args:
        file_path (str): Path to the PHP file.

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
    # Matches: use Namespace\Class [as Alias];
    use_pattern = r'''use\s+([A-Za-z0-9_\\{}]+)\s*(?:as\s+[A-Za-z0-9_$]+)?\s*;'''
    for match in re.finditer(use_pattern, code):
        ns = match.group(1).strip()
        if ns not in report["imports"]:
            report["imports"].append(ns)

    # Matches: require / require_once / include / include_once 'file.php'
    include_pattern = r'''(?:require|require_once|include|include_once)\s*\(?\s*['"]([^'"]+)['"]\s*\)?'''
    for match in re.finditer(include_pattern, code):
        inc = match.group(1)
        if inc not in report["imports"]:
            report["imports"].append(inc)

    # ----------------------------------------------------
    # 2. Extract Classes, Interfaces & Traits
    # ----------------------------------------------------
    # Matches: class ClassName, interface InterfaceName, trait TraitName
    class_pattern = r'''(?:abstract\s+|final\s+)?(?:class|interface|trait)\s+([A-Za-z0-9_$]+)'''
    for match in re.finditer(class_pattern, code):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # ----------------------------------------------------
    # 3. Extract Functions & Methods
    # ----------------------------------------------------
    # Matches: function funcName(...) / public static function funcName(...)
    func_pattern = r'''(?:public|protected|private|static|final|\s)*\s*function\s+([A-Za-z0-9_$]+)\s*\('''
    for match in re.finditer(func_pattern, code):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
