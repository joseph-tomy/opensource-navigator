"""
dependency_resolver.py

Resolves imported modules into actual repository file dependencies
across all supported programming languages (.py, .js, .ts, .java).
"""

from pathlib import Path

from config import SUPPORTED_LANGUAGES
from analyzers.import_analyzer import analyze_dependencies

IGNORED_DIRS = {".git", "node_modules", "venv", "__pycache__", "dist", "build", ".idea", ".vscode"}


def resolve_dependencies(repo_path: str) -> dict:
    """
    Resolve imports into local and external dependencies for all supported language files.

    Args:
        repo_path (str): Repository path.

    Returns:
        dict: Dependency resolution report containing local and external dependencies.
    """
    repo = Path(repo_path)

    if not repo.exists():
        raise FileNotFoundError(f"Repository not found: {repo_path}")

    # Get imports from import analyzer
    dependency_report = analyze_dependencies(repo_path)

    # ------------------------------------
    # Build lookup table across all supported languages
    # ------------------------------------
    module_lookup = {}

    for file_path in repo.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_LANGUAGES:
            if any(part in IGNORED_DIRS for part in file_path.parts):
                continue
            
            # Map file stem (e.g. "app", "UserService", "index") to filename
            module_lookup[file_path.stem] = file_path.name
            
            # Also map full module paths/package names if imported as relative path or java package
            # e.g. "com.example.service.UserService" -> "UserService.java"
            # e.g. "./components/Header" -> "Header.ts"
            clean_rel_path = file_path.relative_to(repo).as_posix()
            module_lookup[clean_rel_path] = file_path.name
            module_lookup[file_path.name] = file_path.name

    # ------------------------------------
    # Resolve dependencies
    # ------------------------------------
    resolved_report = {}

    for file_name, data in dependency_report.items():
        local_dependencies = []
        external_dependencies = []

        for imported_module in data["imports"]:
            # Normalize import module string (e.g., "./utils" -> "utils", "com.pkg.User" -> "User")
            clean_module_stem = Path(imported_module).stem

            if clean_module_stem in module_lookup:
                local_file = module_lookup[clean_module_stem]
                if local_file not in local_dependencies and local_file != file_name:
                    local_dependencies.append(local_file)
            elif imported_module in module_lookup:
                local_file = module_lookup[imported_module]
                if local_file not in local_dependencies and local_file != file_name:
                    local_dependencies.append(local_file)
            else:
                if imported_module not in external_dependencies:
                    external_dependencies.append(imported_module)

        resolved_report[file_name] = {
            "local_dependencies": local_dependencies,
            "external_dependencies": external_dependencies
        }

    return resolved_report