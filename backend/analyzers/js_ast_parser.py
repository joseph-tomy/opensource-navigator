"""
js_ast_parser.py

Parses JavaScript source code (.js) to extract structural metadata:
- Imports
- Classes
- Functions
"""

import re
from pathlib import Path


def parse_js_file(file_path: str) -> dict:
    """
    Parse a JavaScript file and extract imports, classes, and functions.

    Args:
        file_path (str): Path to the JavaScript file.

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
    # Matches: import ... from 'module' OR import 'module'
    es6_import_pattern = r'''import\s+(?:[\w*\s{},$]+\s+from\s+)?['"]([^'"]+)['"]'''
    for match in re.finditer(es6_import_pattern, code):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    # Matches: require('module')
    cjs_import_pattern = r'''require\s*\(\s*['"]([^'"]+)['"]\s*\)'''
    for match in re.finditer(cjs_import_pattern, code):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    # ----------------------------------------------------
    # 2. Extract Classes
    # ----------------------------------------------------
    # Matches: class ClassName [extends ParentClass]
    # Matches: [export] class ClassName [extends ParentClass]
    class_pattern = r'''(?:export\s+)?(?:default\s+)?class\s+([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(class_pattern, code):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # ----------------------------------------------------
    # 3. Extract Functions
    # ----------------------------------------------------
    # Standard & Async functions: function funcName(...) / async function funcName(...)
    func_decl_pattern = r'''(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(func_decl_pattern, code):
        func_name = match.group(1)
        if func_name and func_name not in report["functions"]:
            report["functions"].append(func_name)

    # Arrow functions / Function expressions: const/let/var funcName = (async) (...) => / function(...)
    func_expr_pattern = r'''(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][A-Za-z0-9_$]*)\s*=>'''
    for match in re.finditer(func_expr_pattern, code):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
