"""
language_detector.py

Converts file extensions collected by the file scanner
into human-readable programming languages.
"""

from config import EXTENSION_MAP, get_language_for_extension


def detect_languages(extensions: dict) -> dict:
    """
    Convert file extensions into programming language counts.

    Args:
        extensions (dict):
            Example:
            {
                ".py": 15,
                ".js": 8
            }

    Returns:
        dict:
            Example:
            {
                "Python": 15,
                "JavaScript": 8
            }
    """
    languages = {}

    for extension, count in extensions.items():
        language = get_language_for_extension(extension)
        languages[language] = languages.get(language, 0) + count

    return languages