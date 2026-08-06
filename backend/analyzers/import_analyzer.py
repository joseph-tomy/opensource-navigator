"""
import_analyzer.py

Analyzes dependencies across all supported source code files (.py, .js, .ts, .java)
by extracting imported modules using multi-language AST parsing.
"""

from pathlib import Path

from config import SUPPORTED_LANGUAGES
from analyzers.multi_lang_ast_parser import parse_file

IGNORED_DIRS = {".git", "node_modules", "venv", "__pycache__", "dist", "build", ".idea", ".vscode"}


def analyze_dependencies(repo_path: str) -> dict:
    """
    Analyze imports for every supported source file in a repository.

    Args:
        repo_path (str): Repository path.

    Returns:
        dict: Dependency report mapping relative file names to their extracted imports.
    """
    repo = Path(repo_path)

    if not repo.exists():
        raise FileNotFoundError(f"Repository not found: {repo_path}")

    dependency_report = {}

    for file_path in repo.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_LANGUAGES:
            # Skip ignored directories
            if any(part in IGNORED_DIRS for part in file_path.parts):
                continue

            try:
                ast_report = parse_file(str(file_path))
                dependency_report[file_path.name] = {
                    "imports": ast_report["imports"]
                }
            except Exception:
                # Fallback gracefully if parsing fails for a corrupted file
                dependency_report[file_path.name] = {
                    "imports": []
                }

    return dependency_report