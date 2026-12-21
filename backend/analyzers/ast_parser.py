"""
ast_parser.py

Parses Python source code using Python's built-in AST module.
Extracts imports (including relative `from . import x`), classes with methods
and base classes, standalone/async functions with parameters, docstrings,
line spans, and call sites, plus lines_of_code metadata.
"""

import ast
from pathlib import Path
from typing import Any, Dict, List


def _extract_calls(func_node: ast.AST) -> List[Dict[str, Any]]:
    """Collect direct function/method call names inside a function or method body."""
    calls: List[Dict[str, Any]] = []
    seen = set()
    for node in ast.walk(func_node):
        if isinstance(node, ast.Call):
            callee = None
            if isinstance(node.func, ast.Name):
                callee = node.func.id
            elif isinstance(node.func, ast.Attribute):
                callee = node.func.attr
            if callee and (callee, getattr(node, "lineno", None)) not in seen:
                seen.add((callee, getattr(node, "lineno", None)))
                calls.append({
                    "callee": callee,
                    "line_number": getattr(node, "lineno", None),
                })
    return calls


def _extract_func_info(node: ast.FunctionDef | ast.AsyncFunctionDef) -> Dict[str, Any]:
    """Extract rich metadata dictionary for a function or method AST node."""
    params = [
        {"name": arg.arg, "type_annotation": ast.unparse(arg.annotation) if arg.annotation else None}
        for arg in node.args.args
    ]
    return {
        "name": node.name,
        "visibility": "private" if node.name.startswith("_") and not node.name.startswith("__") else "public",
        "parameters": params,
        "docstring": ast.get_docstring(node),
        "start_line": node.lineno,
        "end_line": getattr(node, "end_lineno", node.lineno),
        "calls": _extract_calls(node),
    }


def _extract_base_name(expr: ast.expr) -> str:
    if isinstance(expr, ast.Name):
        return expr.id
    if isinstance(expr, ast.Attribute):
        return expr.attr
    try:
        return ast.unparse(expr)
    except Exception:
        return ""


def parse_python_file(file_path: str) -> dict:
    """
    Parse a Python file and extract imports, classes (with methods),
    top-level functions (sync and async), and metadata.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(path, "r", encoding="utf-8") as file:
        source_code = file.read()

    tree = ast.parse(source_code)

    lines_of_code = sum(1 for line in source_code.splitlines() if line.strip())

    report: Dict[str, Any] = {
        "file_name": path.name,
        "imports": [],
        "classes": [],
        "functions": [],
        "metadata": {"lines_of_code": lines_of_code},
    }

    # Walk full tree for imports (catches conditional/lazy imports inside functions too)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                report["imports"].append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * (node.level or 0)
            if node.module:
                report["imports"].append(f"{prefix}{node.module}" if node.level else node.module)
            else:
                # e.g. `from . import empty` where node.module is None
                for alias in node.names:
                    report["imports"].append(f"{prefix}{alias.name}")

    # Walk top-level statements so methods stay under their class (not duplicated in functions)
    for stmt in tree.body:
        if isinstance(stmt, ast.ClassDef):
            methods = [
                _extract_func_info(item)
                for item in stmt.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            bases = [b for b in (_extract_base_name(expr) for expr in stmt.bases) if b]
            report["classes"].append({
                "name": stmt.name,
                "base_classes": bases,
                "methods": methods,
                "docstring": ast.get_docstring(stmt),
                "start_line": stmt.lineno,
                "end_line": getattr(stmt, "end_lineno", stmt.lineno),
            })
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            report["functions"].append(_extract_func_info(stmt))

    return report