from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

REPOSITORIES_DIR = BASE_DIR / "repositories"

MAX_REPOSITORY_SIZE_MB = 500
MAX_CACHED_REPOS = 2
MAX_CLONED_REPOS = 2

SUPPORTED_LANGUAGES = [
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".go",
    ".php",
    ".rb"
]

IGNORED_DIRS = {
    ".git",
    "node_modules",
    "venv",
    "site-packages",
    "__pycache__",
    "dist",
    "build",
    "vendor",
}

EXTENSION_MAP = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript (React)",
    ".ts": "TypeScript",
    ".tsx": "TypeScript (React)",
    ".java": "Java",
    ".c": "C",
    ".cpp": "C++",
    ".h": "C/C++ Header",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".json": "JSON",
    ".xml": "XML",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".sql": "SQL",
    ".md": "Markdown",
    ".txt": "Text",
    ".sh": "Shell",
    ".bat": "Batch",
    ".dockerfile": "Docker",
}


def get_language_for_extension(extension: str, normalize_react: bool = False) -> str:
    """Return the human-readable language name for a file extension."""
    lang = EXTENSION_MAP.get(extension.lower(), "Unknown")
    if normalize_react:
        if lang == "JavaScript (React)":
            return "JavaScript"
        if lang == "TypeScript (React)":
            return "TypeScript"
    return lang


def is_ignored_dir(dir_name: str) -> bool:
    """Return True if a directory name should be skipped during repository scans."""
    return dir_name.lower() in IGNORED_DIRS or (dir_name.startswith(".") and dir_name not in {".", ".."})


REPOSITORIES_DIR.mkdir(exist_ok=True)