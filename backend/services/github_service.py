"""
github_service.py

Handles fast, network-resilient GitHub repository cloning.
Enforces non-blocking timeouts (15s max) and GIT_TERMINAL_PROMPT=0 so the API never hangs indefinitely.
"""

import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urlparse

from config import (
    MAX_CLONED_REPOS,
    MAX_REPOSITORY_SIZE_MB,
    REPOSITORIES_DIR,
    SUPPORTED_LANGUAGES,
    is_ignored_dir,
)

_VALID_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class GitHubServiceError(Exception):
    """Exception raised when GitHub cloning fails or times out."""

    pass


def _parse_github_repo_url(repo_url: str) -> Tuple[str, str, str]:
    """
    Validate and normalize a GitHub repository URL.

    Returns:
        (owner, repo_name, canonical_clone_url)

    Raises:
        GitHubServiceError: If the URL is malformed or contains invalid characters.
    """
    raw = (repo_url or "").strip()
    if not raw:
        raise GitHubServiceError("GitHub repository URL cannot be empty.")

    if "\\" in raw or any(ch.isspace() for ch in raw):
        raise GitHubServiceError(
            f"Invalid GitHub URL '{raw}'. Remove spaces/backslashes — expected https://github.com/<owner>/<repo>."
        )

    # Support SSH forms: git@github.com:owner/repo(.git) and ssh://git@github.com/owner/repo(.git)
    if raw.startswith("git@github.com:") or raw.startswith("ssh://git@github.com/"):
        prefix = "git@github.com:" if raw.startswith("git@github.com:") else "ssh://git@github.com/"
        ssh_path = raw[len(prefix):].strip("/")
        segments = ssh_path.split("/")
        if len(segments) < 2:
            raise GitHubServiceError(
                f"Invalid GitHub SSH URL '{raw}'. Expected git@github.com:<owner>/<repo>.git."
            )
        owner = segments[0]
        repo_name = segments[1].removesuffix(".git")
        canonical_url = f"git@github.com:{owner}/{repo_name}.git"
    else:
        parsed = urlparse(raw)
        if parsed.scheme not in ("http", "https") or (parsed.hostname or "").lower() not in {"github.com", "www.github.com"}:
            raise GitHubServiceError(
                f"Invalid GitHub URL '{raw}'. Expected https://github.com/<owner>/<repo>."
            )
        segments = [seg for seg in parsed.path.split("/") if seg]
        if len(segments) < 2:
            raise GitHubServiceError(
                f"Invalid GitHub URL '{raw}'. Expected https://github.com/<owner>/<repo>."
            )
        # Allow URLs like https://github.com/owner/repo/tree/main by taking the first two segments
        owner = segments[0]
        repo_name = segments[1].removesuffix(".git")
        canonical_url = f"https://github.com/{owner}/{repo_name}.git"

    if (
        owner in {".", ".."}
        or repo_name in {".", ".."}
        or ".." in owner
        or ".." in repo_name
        or not _VALID_SEGMENT_RE.match(owner)
        or not _VALID_SEGMENT_RE.match(repo_name)
    ):
        raise GitHubServiceError(
            f"Invalid GitHub owner or repository name in URL '{raw}'. Expected https://github.com/<owner>/<repo>."
        )

    return owner, repo_name, canonical_url


def _has_source_files(directory: Path) -> bool:
    """Check if directory contains at least one supported source code file."""
    if not directory.exists():
        return False
    supported = {ext.lower() for ext in SUPPORTED_LANGUAGES}
    for _, dirnames, filenames in os.walk(directory):
        dirnames[:] = [d for d in dirnames if not is_ignored_dir(d)]
        for filename in filenames:
            if os.path.splitext(filename)[1].lower() in supported:
                return True
    return False


def _force_remove_readonly(func, path, exc_info=None) -> None:
    """Clear read-only bits (common on Windows .git pack files) and retry removal."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def _cleanup_dir(target_path: Path, repos_root: Path) -> bool:
    """Safely remove a clone directory strictly inside REPOSITORIES_DIR."""
    try:
        if target_path.is_symlink():
            return False
        resolved_target = target_path.resolve()
        resolved_target.relative_to(repos_root)
        if resolved_target != repos_root and resolved_target.exists():
            shutil.rmtree(resolved_target, onerror=_force_remove_readonly)
            return not resolved_target.exists()
    except (ValueError, OSError):
        pass
    return False


def _dir_size_bytes(directory: Path) -> int:
    total = 0
    for root, _, files in os.walk(directory):
        for fname in files:
            try:
                total += os.stat(os.path.join(root, fname)).st_size
            except OSError:
                continue
    return total


def prune_cloned_repositories(
    keep_path: Optional[Path] = None,
    max_repos: int = MAX_CLONED_REPOS,
    max_size_mb: int = MAX_REPOSITORY_SIZE_MB,
) -> List[str]:
    """
    Evict oldest cloned directories strictly inside REPOSITORIES_DIR when count
    exceeds `max_repos` or total size exceeds `max_size_mb`.
    Never deletes `keep_path` or anything outside REPOSITORIES_DIR.
    """
    repos_root = REPOSITORIES_DIR.resolve()
    if not repos_root.exists():
        return []

    keep_resolved = keep_path.resolve() if keep_path is not None else None
    max_bytes = max_size_mb * 1024 * 1024

    entries: List[Tuple[float, Path, int]] = []
    for child in repos_root.iterdir():
        if child.is_symlink() or not child.is_dir():
            continue
        try:
            resolved = child.resolve()
            resolved.relative_to(repos_root)
            mtime = child.stat().st_mtime
            size = _dir_size_bytes(resolved)
            entries.append((mtime, resolved, size))
        except (ValueError, OSError):
            continue

    # 1. Evict oldest-first while count exceeds max_repos
    entries.sort(key=lambda item: item[0])
    total_size = sum(item[2] for item in entries)
    remaining_count = len(entries)
    remaining: List[Tuple[float, Path, int]] = []
    removed: List[str] = []

    for entry in entries:
        _, path_obj, size = entry
        if remaining_count > max_repos and not (keep_resolved is not None and path_obj == keep_resolved):
            if _cleanup_dir(path_obj, repos_root):
                removed.append(path_obj.name)
                remaining_count -= 1
                total_size -= size
                continue
        remaining.append(entry)

    # 2. If total size still exceeds max_bytes, evict largest-first so one huge repo
    #    doesn't wipe healthy smaller clones.
    if total_size > max_bytes:
        remaining.sort(key=lambda item: item[2], reverse=True)
        for _, path_obj, size in remaining:
            if total_size <= max_bytes:
                break
            if keep_resolved is not None and path_obj == keep_resolved:
                continue
            if _cleanup_dir(path_obj, repos_root):
                removed.append(path_obj.name)
                remaining_count -= 1
                total_size -= size

    return removed


def clear_cloned_repositories() -> List[str]:
    """Safely remove all cloned repositories and stray files strictly inside REPOSITORIES_DIR."""
    repos_root = REPOSITORIES_DIR.resolve()
    if not repos_root.exists():
        return []
    removed: List[str] = []
    for child in repos_root.iterdir():
        if child.is_symlink():
            continue
        if child.is_dir():
            if _cleanup_dir(child, repos_root):
                removed.append(child.name)
        elif child.is_file():
            try:
                resolved = child.resolve()
                resolved.relative_to(repos_root)
                os.chmod(resolved, stat.S_IWRITE)
                resolved.unlink()
                removed.append(child.name)
            except (ValueError, OSError):
                continue
    return removed


def clone_repository(repo_url: str, force_reclone: bool = False, timeout_seconds: int = 15) -> str:
    """
    Validate and shallow-clone a GitHub repository (--depth 1).
    """
    if not repo_url:
        return ""

    owner, repo_name_str, canonical_url = _parse_github_repo_url(repo_url)
    repo_dir_name = f"{owner}_{repo_name_str}"

    repos_root = REPOSITORIES_DIR.resolve()
    local_path = (repos_root / repo_dir_name).resolve()

    # Ensure destination path stays strictly inside REPOSITORIES_DIR
    try:
        local_path.relative_to(repos_root)
    except ValueError as e:
        raise GitHubServiceError(f"Unsafe target directory for repository '{repo_dir_name}'.") from e

    # 1. Instant Local Reuse: If valid repository already exists with source files, return immediately
    if local_path.exists() and _has_source_files(local_path) and not force_reclone:
        print(f"Repository '{repo_dir_name}' found locally. Instant analysis.")
        try:
            os.utime(local_path, None)
        except OSError:
            pass
        prune_cloned_repositories(keep_path=local_path)
        return str(local_path)

    # 2. If target exists (corrupt/empty or force_reclone), clone into a temp dir and swap on success
    existing_is_corrupt = local_path.exists() and not _has_source_files(local_path)
    replacing_existing = local_path.exists()
    target_path = local_path
    if replacing_existing:
        timestamp_str = str(int(time.time() * 1000))
        target_path = (repos_root / f"{repo_dir_name}.tmp_{timestamp_str}").resolve()

    print(f"Shallow cloning {canonical_url} into {target_path} (timeout={timeout_seconds}s)...")

    # Set non-interactive Git environment variables
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_HTTP_CONNECT_TIMEOUT"] = "5"
    env["GIT_LOW_SPEED_LIMIT"] = "1000"
    env["GIT_LOW_SPEED_TIME"] = "10"

    cmd = ["git", "clone", "--depth", "1", "--", canonical_url, str(target_path)]

    try:
        res = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_seconds,
            env=env,
        )

        if res.returncode != 0:
            _cleanup_dir(target_path, repos_root)
            if existing_is_corrupt:
                _cleanup_dir(local_path, repos_root)
            err_msg = res.stderr.strip() or res.stdout.strip()
            raise GitHubServiceError(f"Git clone failed: {err_msg}")

        final_path = target_path
        if replacing_existing:
            _cleanup_dir(local_path, repos_root)
            if not local_path.exists():
                target_path.rename(local_path)
                final_path = local_path

        print("Shallow clone complete.")
        prune_cloned_repositories(keep_path=final_path)
        return str(final_path)

    except subprocess.TimeoutExpired:
        _cleanup_dir(target_path, repos_root)
        if existing_is_corrupt:
            _cleanup_dir(local_path, repos_root)
        raise GitHubServiceError(
            f"GitHub clone timed out after {timeout_seconds} seconds. "
            "Please check your network connection or enter a local repository directory path (e.g. '.')."
        )
    except Exception as e:
        if isinstance(e, GitHubServiceError):
            raise
        _cleanup_dir(target_path, repos_root)
        if existing_is_corrupt:
            _cleanup_dir(local_path, repos_root)
        raise GitHubServiceError(f"Error cloning repository: {e}")