"""
github_service.py

Handles fast, network-resilient GitHub repository cloning.
Enforces non-blocking timeouts (15s max) and GIT_TERMINAL_PROMPT=0 so the API never hangs indefinitely.
"""

import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Tuple
from urllib.parse import urlparse

from config import REPOSITORIES_DIR, SUPPORTED_LANGUAGES, is_ignored_dir

_VALID_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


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

    # Support SSH form: git@github.com:owner/repo(.git)
    if raw.startswith("git@github.com:"):
        ssh_path = raw[len("git@github.com:"):].strip("/")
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


def _cleanup_dir(target_path: Path, repos_root: Path) -> None:
    """Safely remove a partial/failed clone directory inside REPOSITORIES_DIR."""
    try:
        resolved_target = target_path.resolve()
        resolved_target.relative_to(repos_root)
        if resolved_target != repos_root and resolved_target.exists():
            shutil.rmtree(resolved_target, ignore_errors=True)
    except (ValueError, OSError):
        pass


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
        return str(local_path)

    # 2. If target directory exists but is empty/corrupt, generate a unique target path
    target_path = local_path
    if local_path.exists() and (not _has_source_files(local_path) or force_reclone):
        timestamp_str = str(int(time.time()))
        target_path = (repos_root / f"{repo_dir_name}_{timestamp_str}").resolve()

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
            err_msg = res.stderr.strip() or res.stdout.strip()
            raise GitHubServiceError(f"Git clone failed: {err_msg}")

        print("Shallow clone complete.")
        return str(target_path)

    except subprocess.TimeoutExpired:
        _cleanup_dir(target_path, repos_root)
        raise GitHubServiceError(
            f"GitHub clone timed out after {timeout_seconds} seconds. "
            "Please check your network connection or enter a local repository directory path (e.g. '.')."
        )
    except Exception as e:
        if isinstance(e, GitHubServiceError):
            raise
        _cleanup_dir(target_path, repos_root)
        raise GitHubServiceError(f"Error cloning repository: {e}")