"""
issue_analyzer.py

Analyzes repository files against GitHub issue keywords across all supported source code languages (.py, .js, .ts, .java).
"""

import re
from pathlib import Path

from config import SUPPORTED_LANGUAGES
from analyzers.multi_lang_ast_parser import parse_file

IGNORED_DIRS = {".git", "node_modules", "venv", "__pycache__", "dist", "build", ".idea", ".vscode"}


def analyze_issue(repo_path: str, issue: str) -> dict:
    """
    Analyze a GitHub issue and find relevant files across supported languages.

    Args:
        repo_path (str): Repository path.
        issue (str): GitHub issue title/description.

    Returns:
        dict: Issue analysis report containing ranked file matches.
    """
    repo = Path(repo_path)

    if not repo.exists():
        raise FileNotFoundError(f"Repository not found: {repo_path}")

    # Convert issue into keywords
    keywords = re.findall(r"\w+", issue.lower())
    report = []

    for file_path in repo.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_LANGUAGES:
            if any(part in IGNORED_DIRS for part in file_path.parts):
                continue

            try:
                ast_report = parse_file(str(file_path))
            except Exception:
                ast_report = {"functions": [], "classes": [], "imports": []}

            score = 0
            searchable_text = []

            # Filename stem
            searchable_text.append(file_path.stem.lower())

            # Functions, classes, imports
            searchable_text.extend(name.lower() for name in ast_report["functions"])
            searchable_text.extend(name.lower() for name in ast_report["classes"])
            searchable_text.extend(name.lower() for name in ast_report["imports"])

            # Count keyword matches
            for keyword in keywords:
                for item in searchable_text:
                    if keyword in item:
                        score += 1

            report.append({
                "file": file_path.name,
                "score": score
            })

    # Sort highest score first
    report.sort(key=lambda x: x["score"], reverse=True)

    return {
        "issue": issue,
        "keywords": keywords,
        "matches": report
    }