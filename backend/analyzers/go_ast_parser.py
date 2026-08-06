"""
go_ast_parser.py

Parses Go source code (.go) to extract structural metadata:
- Imports
- Structs and Interfaces (Classes)
- Functions and Receiver Methods
"""

import re
from pathlib import Path


def parse_go_file(file_path: str) -> dict:
    """
    Parse a Go file and extract imports, structs/interfaces, and functions.

    Args:
        file_path (str): Path to the Go file.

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
    # Single import: import "fmt" or import alias "net/http"
    single_import = r'''import\s+(?:[A-Za-z0-9_$]+\s+)?['"]([^'"]+)['"]'''
    for match in re.finditer(single_import, code):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    # Block import: import ( ... )
    block_import_pattern = r'''import\s*\(([^)]+)\)'''
    for block in re.finditer(block_import_pattern, code, re.DOTALL):
        block_text = block.group(1)
        line_matches = re.finditer(r'''['"]([^'"]+)['"]''', block_text)
        for m in line_matches:
            pkg = m.group(1)
            if pkg not in report["imports"]:
                report["imports"].append(pkg)

    # ----------------------------------------------------
    # 2. Extract Structs & Interfaces (Classes)
    # ----------------------------------------------------
    # Matches: type StructName struct / type InterfaceName interface
    type_decl_pattern = r'''type\s+([A-Za-z0-9_$]+)\s+(?:struct|interface)'''
    for match in re.finditer(type_decl_pattern, code):
        type_name = match.group(1)
        if type_name not in report["classes"]:
            report["classes"].append(type_name)

    # ----------------------------------------------------
    # 3. Extract Functions & Receiver Methods
    # ----------------------------------------------------
    # Matches: func FuncName(...) OR func (r *Receiver) MethodName(...)
    func_pattern = r'''func\s+(?:\([^)]+\)\s+)?([A-Za-z0-9_$]+)\s*\('''
    for match in re.finditer(func_pattern, code):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
