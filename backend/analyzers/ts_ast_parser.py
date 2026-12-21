"""
ts_ast_parser.py

Parses TypeScript source code (.ts) to extract structural metadata:
- Imports
- Classes, Interfaces, and Enums
- Functions
"""

import re
from pathlib import Path

from analyzers._comment_stripper import count_code_lines, prepare_code


def parse_ts_file(file_path: str) -> dict:
    """
    Parse a TypeScript file and extract imports, classes/interfaces/enums, functions, and LOC metadata.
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
    ts_import_pattern = r'''import\s+(?:type\s+)?(?:[\w*\s{},$]+\s+from\s+)?['"]([^'"]+)['"]'''
    for match in re.finditer(ts_import_pattern, no_comments):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    cjs_import_pattern = r'''require\s*\(\s*['"]([^'"]+)['"]\s*\)'''
    for match in re.finditer(cjs_import_pattern, no_comments):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    # 2. Extract Classes, Interfaces & Enums (including export default)
    type_decl_pattern = r'''(?:export\s+)?(?:default\s+)?(?:class|interface|enum)\s+([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(type_decl_pattern, code_clean):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # 3. Extract Functions (including export default)
    func_decl_pattern = r'''(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(func_decl_pattern, code_clean):
        func_name = match.group(1)
        if func_name and func_name not in report["functions"]:
            report["functions"].append(func_name)

    func_expr_pattern = r'''(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?::\s*[^=]+)?\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][A-Za-z0-9_$]*)(?:\s*:\s*[^=>]+)?\s*=>'''
    for match in re.finditer(func_expr_pattern, code_clean):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
