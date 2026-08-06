"""
complexity_analyzer.py

Calculates code metrics across all supported languages (.py, .js, .ts, .java).
"""

from pathlib import Path

from config import SUPPORTED_LANGUAGES
from analyzers.multi_lang_ast_parser import parse_file

IGNORED_DIRS = {".git", "node_modules", "venv", "__pycache__", "dist", "build", ".idea", ".vscode"}


def analyze_complexity(repo_path: str) -> dict:
    """
    Analyze repository complexity for Python, JavaScript, TypeScript, and Java files.

    Args:
        repo_path (str): Repository path.

    Returns:
        dict: Complexity report mapping file names to metrics.
    """
    repo = Path(repo_path)

    if not repo.exists():
        raise FileNotFoundError(f"Repository not found: {repo_path}")

    report = {}

    for file_path in repo.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_LANGUAGES:
            if any(part in IGNORED_DIRS for part in file_path.parts):
                continue

            try:
                ast_report = parse_file(str(file_path))
            except Exception:
                ast_report = {"functions": [], "classes": [], "imports": []}

            with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
                lines = file.readlines()

            total_lines = len(lines)
            blank_lines = 0
            comment_lines = 0

            for line in lines:
                stripped = line.strip()
                if stripped == "":
                    blank_lines += 1
                elif stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*"):
                    comment_lines += 1

            report[file_path.name] = {
                "lines": total_lines,
                "blank_lines": blank_lines,
                "comment_lines": comment_lines,
                "functions": len(ast_report["functions"]),
                "classes": len(ast_report["classes"]),
                "imports": len(ast_report["imports"])
            }

    return report