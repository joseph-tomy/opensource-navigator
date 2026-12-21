"""
java_ast_parser.py

Parses Java source code (.java) to extract structural metadata:
- Imports
- Classes, Interfaces, and Enums
- Methods and Functions
"""

import re
from pathlib import Path

from analyzers._comment_stripper import count_code_lines, prepare_code


def parse_java_file(file_path: str) -> dict:
    """
    Parse a Java file and extract imports, classes/interfaces/enums, methods, and LOC metadata.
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

    # 1. Extract Imports
    import_pattern = r'''import\s+(?:static\s+)?([A-Za-z0-9_$.*]+)\s*;'''
    for match in re.finditer(import_pattern, no_comments):
        import_name = match.group(1)
        if import_name not in report["imports"]:
            report["imports"].append(import_name)

    # 2. Extract Classes, Interfaces, Enums
    class_pattern = r'''(?:public|protected|private|static|abstract|final|\s)*\s*(?:class|interface|enum)\s+([A-Za-z0-9_$]+)'''
    for match in re.finditer(class_pattern, code_clean):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # 3. Extract Methods / Functions (excluding constructors & control keywords)
    method_pattern = r'''(?:public|protected|private|static|final|synchronized|abstract|\s)+[\w<>\[\]]+\s+([A-Za-z0-9_$]+)\s*\([^)]*\)\s*(?:throws\s+[\w\s,]+)?\s*\{'''
    keywords_to_ignore = {"if", "while", "for", "switch", "catch", "synchronized", "class"}
    class_name_set = set(report["classes"])

    for match in re.finditer(method_pattern, code_clean):
        method_name = match.group(1)
        if (
            method_name not in keywords_to_ignore
            and method_name not in class_name_set
            and method_name not in report["functions"]
        ):
            report["functions"].append(method_name)

    return report
