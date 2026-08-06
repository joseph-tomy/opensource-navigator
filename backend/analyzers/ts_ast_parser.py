"""
ts_ast_parser.py

Parses TypeScript source code (.ts) to extract structural metadata:
- Imports
- Classes, Interfaces, and Enums
- Functions
"""

import re
from pathlib import Path


def parse_ts_file(file_path: str) -> dict:
    """
    Parse a TypeScript file and extract imports, classes/interfaces/enums, and functions.

    Args:
        file_path (str): Path to the TypeScript file.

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
    # Matches: import ... from 'module' OR import type ... from 'module'
    ts_import_pattern = r'''import\s+(?:type\s+)?(?:[\w*\s{},$]+\s+from\s+)?['"]([^'"]+)['"]'''
    for match in re.finditer(ts_import_pattern, code):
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
    # 2. Extract Classes, Interfaces & Enums
    # ----------------------------------------------------
    # Matches: class ClassName, interface InterfaceName, enum EnumName
    type_decl_pattern = r'''(?:export\s+)?(?:class|interface|enum)\s+([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(type_decl_pattern, code):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # ----------------------------------------------------
    # 3. Extract Functions
    # ----------------------------------------------------
    # Function declarations: function funcName<T>(...) / async function funcName(...)
    func_decl_pattern = r'''(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)'''
    for match in re.finditer(func_decl_pattern, code):
        func_name = match.group(1)
        if func_name and func_name not in report["functions"]:
            report["functions"].append(func_name)

    # Arrow functions / Function expressions with optional variable & return type annotations
    func_expr_pattern = r'''(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?::\s*[^=]+)?\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][A-Za-z0-9_$]*)(?:\s*:\s*[^=>]+)?\s*=>'''
    for match in re.finditer(func_expr_pattern, code):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
