import os
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from config import SUPPORTED_LANGUAGES, is_ignored_dir

_SUPPORTED_EXTS = {ext.lower() for ext in SUPPORTED_LANGUAGES}


def scan_repository(
    repo_path: str,
    include_source_files: bool = False,
    ignored_paths: Optional[Set[str]] = None,
) -> dict:
    """
    Scan a repository once using os.walk with ignored-directory pruning.

    Args:
        repo_path (str): Path to the repository.
        include_source_files (bool): When True, also include a list of
            (absolute_path, size_bytes) tuples for supported source files.
        ignored_paths (Optional[Set[str]]): Absolute directory paths to skip.

    Returns:
        dict: Repository statistics (and optional 'source_files').
    """
    repo = Path(repo_path)

    if not repo.exists():
        raise FileNotFoundError(f"Repository not found: {repo_path}")

    resolved_root = repo.resolve()
    norm_ignored_paths = {
        os.path.normcase(os.path.abspath(p)) for p in (ignored_paths or ())
    }
    extensions: Dict[str, int] = {}
    source_files: List[Tuple[str, int]] = []

    report = {
        "repository_name": resolved_root.name,
        "repository_path": str(resolved_root),
        "total_files": 0,
        "total_directories": 0,
        "total_size_bytes": 0,
        "extensions": extensions,
    }

    for current_root, dirnames, filenames in os.walk(resolved_root):
        # Prune ignored/hidden directories and explicitly ignored absolute paths in-place
        dirnames[:] = [
            d for d in dirnames
            if not is_ignored_dir(d)
            and os.path.normcase(os.path.abspath(os.path.join(current_root, d))) not in norm_ignored_paths
        ]
        report["total_directories"] += len(dirnames)

        for filename in filenames:
            full_path = os.path.join(current_root, filename)
            try:
                file_size = os.stat(full_path).st_size
            except OSError:
                continue

            report["total_files"] += 1
            report["total_size_bytes"] += file_size

            extension = os.path.splitext(filename)[1].lower()
            ext_key = extension if extension else "No Extension"
            extensions[ext_key] = extensions.get(ext_key, 0) + 1

            if include_source_files and extension in _SUPPORTED_EXTS:
                source_files.append((full_path, file_size))

    if include_source_files:
        report["source_files"] = source_files

    return report