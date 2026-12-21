"""
go_ast_parser.py

Parses Go source code (.go) to extract structural metadata:
- Imports
- Structs and Interfaces (Classes)
- Functions and Receiver Methods
"""

import re
from pathlib import Path

from analyzers._comment_stripper import count_code_lines, prepare_code


def parse_go_file(file_path: str) -> dict:
    """
    Parse a Go file and extract imports, structs/interfaces, functions, and LOC metadata.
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
    single_import = r'''import\s+(?:[A-Za-z0-9_$]+\s+)?['"]([^'"]+)['"]'''
    for match in re.finditer(single_import, no_comments):
        module_name = match.group(1)
        if module_name not in report["imports"]:
            report["imports"].append(module_name)

    block_import_pattern = r'''import\s*\(([^)]+)\)'''
    for block in re.finditer(block_import_pattern, no_comments, re.DOTALL):
        block_text = block.group(1)
        for m in re.finditer(r'''['"]([^'"]+)['"]''', block_text):
            pkg = m.group(1)
            if pkg not in report["imports"]:
                report["imports"].append(pkg)

    # 2. Extract Structs & Interfaces (comments and strings stripped)
    type_decl_pattern = r'''type\s+([A-Za-z0-9_$]+)\s+(?:struct|interface)'''
    for match in re.finditer(type_decl_pattern, code_clean):
        type_name = match.group(1)
        if type_name not in report["classes"]:
            report["classes"].append(type_name)

    # 3. Extract Functions & Receiver Methods (comments and strings stripped)
    func_pattern = r'''func\s+(?:\([^)]+\)\s+)?([A-Za-z0-9_$]+)\s*\('''
    for match in re.finditer(func_pattern, code_clean):
        func_name = match.group(1)
        if func_name not in report["functions"]:
            report["functions"].append(func_name)

    return report
