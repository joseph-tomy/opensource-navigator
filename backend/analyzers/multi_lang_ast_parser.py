"""
multi_lang_ast_parser.py

Unified AST parser router that dispatches parsing tasks to language-specific parsers
based on file extension (.py, .js, .ts, .java, .go, .php, .rb).
"""

from pathlib import Path

from analyzers.ast_parser import parse_python_file
from analyzers.js_ast_parser import parse_js_file
from analyzers.ts_ast_parser import parse_ts_file
from analyzers.java_ast_parser import parse_java_file
from analyzers.go_ast_parser import parse_go_file
from analyzers.php_ast_parser import parse_php_file
from analyzers.ruby_ast_parser import parse_ruby_file


def parse_file(file_path: str) -> dict:
    """
    Parse a source file based on its extension.

    Args:
        file_path (str): Path to the source file.

    Returns:
        dict: Standardized AST report matching Python's AST parser output format:
              {
                  "file_name": str,
                  "imports": list[str],
                  "classes": list[str],
                  "functions": list[str]
              }

    Raises:
        FileNotFoundError: If the specified file does not exist.
        ValueError: If the file extension is unsupported.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = path.suffix.lower()

    if ext == ".py":
        return parse_python_file(str(path))
    elif ext in (".js", ".jsx"):
        return parse_js_file(str(path))
    elif ext in (".ts", ".tsx"):
        return parse_ts_file(str(path))
    elif ext == ".java":
        return parse_java_file(str(path))
    elif ext == ".go":
        return parse_go_file(str(path))
    elif ext == ".php":
        return parse_php_file(str(path))
    elif ext == ".rb":
        return parse_ruby_file(str(path))
    else:
        raise ValueError(f"Unsupported file extension for AST parsing: {ext}")
