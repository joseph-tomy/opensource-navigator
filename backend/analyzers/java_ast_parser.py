"""
java_ast_parser.py

Parses Java source code (.java) to extract structural metadata:
- Imports
- Classes, Interfaces, and Enums
- Methods and Functions
"""

import re
from pathlib import Path


def parse_java_file(file_path: str) -> dict:
    """
    Parse a Java file and extract imports, classes, and methods/functions.

    Args:
        file_path (str): Path to the Java file.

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
    # Matches: import [static] package.Class;
    import_pattern = r'''import\s+(?:static\s+)?([A-Za-z0-9_$.*]+)\s*;'''
    for match in re.finditer(import_pattern, code):
        import_name = match.group(1)
        if import_name not in report["imports"]:
            report["imports"].append(import_name)

    # ----------------------------------------------------
    # 2. Extract Classes, Interfaces, Enums
    # ----------------------------------------------------
    # Matches: public/private/protected class/interface/enum ClassName
    class_pattern = r'''(?:public|protected|private|static|abstract|final|\s)*\s*(?:class|interface|enum)\s+([A-Za-z0-9_$]+)'''
    for match in re.finditer(class_pattern, code):
        class_name = match.group(1)
        if class_name not in report["classes"]:
            report["classes"].append(class_name)

    # ----------------------------------------------------
    # 3. Extract Methods / Functions
    # ----------------------------------------------------
    # Matches Java method signatures: (public/private/protected static final void/Type methodName(...))
    method_pattern = r'''(?:public|protected|private|static|final|synchronized|abstract|\s)+[\w<>\[\]]+\s+([A-Za-z0-9_$]+)\s*\([^)]*\)\s*(?:throws\s+[\w\s,]+)?\s*\{'''
    keywords_to_ignore = {"if", "while", "for", "switch", "catch", "synchronized", "class"}

    for match in re.finditer(method_pattern, code):
        method_name = match.group(1)
        if method_name not in keywords_to_ignore and method_name not in report["functions"]:
            report["functions"].append(method_name)

    return report
