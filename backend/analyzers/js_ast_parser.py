"""
js_ast_parser.py

Parses JavaScript source code (.js) to extract structural metadata:
- Imports
- Classes
- Functions
"""

import re
from pathlib import Path

from analyzers._comment_stripper import count_code_lines, prepare_code


def parse_js_file(file_path: str) -> dict:
    """
    Parse a JavaScript file and extract imports, classes, functions, and LOC metadata.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(path, "r", encoding="utf-8", errors="ignore") as file:
        code = file.read()

    no_comments, code_clean = prepare_code(code, style="c")

    report = {
        "file_name": path.name,
        "imports": [],
        "classes": [],
        "functions": [],
        "metadata": {"lines_of_code": count_code_lines(code)},
    }

    # 1. Extract Imports (comments stripped, strings preserved)
    es6_import_pattern = r'''import\s+(?:[\w*\s{},$]+\s+from\s+)?['"]([^'"]+)['"]'''
    for match in re.finditer(es6_import_pattern, no_comments):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    cjs_import_pattern = r'''require\s*\(\s*['"]([^'"]+)['"]\s*\)'''
    for match in re.finditer(cjs_import_pattern, no_comments):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    # 2. Extract Classes (comments and strings stripped)
    class_pattern = r'''(?:export\s+)?(?:default\s+)?class\s+([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(class_pattern, code_clean):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # 3. Extract Functions (comments and strings stripped)
    func_decl_pattern = r'''(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(func_decl_pattern, code_clean):
        func_name = match.group(1)
        if func_name and func_name not in report["functions"]:
            report["functions"].append(func_name)

    func_expr_pattern = r'''(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][A-Za-z0-9_$]*)\s*=>'''
    for match in re.finditer(func_expr_pattern, code_clean):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
