"""
github_service.py

Handles fast, network-resilient GitHub repository cloning.
Enforces non-blocking timeouts (15s max) and GIT_TERMINAL_PROMPT=0 so the API never hangs indefinitely.
"""

import os
import subprocess
import time
from pathlib import Path

from config import REPOSITORIES_DIR, SUPPORTED_LANGUAGES, is_ignored_dir


class GitHubServiceError(Exception):
    """Exception raised when GitHub cloning fails or times out."""

    pass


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


def clone_repository(repo_url: str, force_reclone: bool = False, timeout_seconds: int = 15) -> str:
    """
    Clone a GitHub repository using fast shallow cloning (--depth 1).
    """
    if not repo_url:
        return ""

    cleaned_url = repo_url.rstrip("/").removesuffix(".git")

    parts = cleaned_url.split("/")

    if len(parts) >= 2 and ("github.com" in parts[-3] or "github.com" in parts[-2]):
        owner = parts[-2]
        repo_name_str = parts[-1]
        repo_dir_name = f"{owner}_{repo_name_str}"
    else:
        repo_dir_name = parts[-1]

    local_path = REPOSITORIES_DIR / repo_dir_name

    # 1. Instant Local Reuse: If valid repository already exists with source files, return immediately
    if local_path.exists() and _has_source_files(local_path) and not force_reclone:
        print(f"Repository '{repo_dir_name}' found locally. Instant analysis.")
        return str(local_path)

    # 2. If target directory exists but is empty/corrupt, generate a unique target path
    target_path = local_path
    if local_path.exists() and (not _has_source_files(local_path) or force_reclone):
        timestamp_str = str(int(time.time()))
        target_path = REPOSITORIES_DIR / f"{repo_dir_name}_{timestamp_str}"

    print(f"Shallow cloning {repo_url} into {target_path} (timeout={timeout_seconds}s)...")

    # Set non-interactive Git environment variables
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_HTTP_CONNECT_TIMEOUT"] = "5"
    env["GIT_LOW_SPEED_LIMIT"] = "1000"
    env["GIT_LOW_SPEED_TIME"] = "10"

    cmd = ["git", "clone", "--depth", "1", repo_url, str(target_path)]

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
            err_msg = res.stderr.strip() or res.stdout.strip()
            raise GitHubServiceError(f"Git clone failed: {err_msg}")

        print("Shallow clone complete.")
        return str(target_path)

    except subprocess.TimeoutExpired:
        # If clone timed out, clean up partial target folder
        if target_path.exists():
            import shutil
            try:
                shutil.rmtree(target_path, ignore_errors=True)
            except Exception:
                pass
        raise GitHubServiceError(
            f"GitHub clone timed out after {timeout_seconds} seconds. "
            "Please check your network connection or enter a local repository directory path (e.g. '.')."
        )
    except Exception as e:
        if isinstance(e, GitHubServiceError):
            raise
        raise GitHubServiceError(f"Error cloning repository: {e}")