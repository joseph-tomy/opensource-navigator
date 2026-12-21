"""
_comment_stripper.py

Lightweight, newline-preserving comment and string-literal stripper for
regex-based language parsers (JS, TS, Java, Go, PHP, Ruby).
"""

import re
from typing import Tuple


_C_STYLE_TOKEN_RE = re.compile(
    r"//[^\n]*"                          # single-line comment
    r"|/\*[\s\S]*?\*/"                   # block comment
    r'|"(?:\\.|[^"\\])*"'                # double-quoted string
    r"|'(?:\\.|[^'\\])*'"                # single-quoted string
    r"|`(?:\\.|[^`\\])*`",               # template literal / raw string
)

_HASH_COMMENT_TOKEN_RE = re.compile(
    r"#[^\n]*"                           # hash line comment
    r'|"(?:\\.|[^"\\])*"'                # double-quoted string
    r"|'(?:\\.|[^'\\])*'",               # single-quoted string
)

_PHP_TOKEN_RE = re.compile(
    r"//[^\n]*"                          # C++ style single-line comment
    r"|#[^\n]*"                          # hash single-line comment
    r"|/\*[\s\S]*?\*/"                   # block comment
    r'|"(?:\\.|[^"\\])*"'                # double-quoted string
    r"|'(?:\\.|[^'\\])*'",               # single-quoted string
)


def _blank_preserving_newlines(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def _strip(code: str, pattern: re.Pattern, strip_strings: bool) -> str:
    def repl(match: re.Match) -> str:
        tok = match.group(0)
        is_string = tok[0] in ('"', "'", "`")
        if is_string and not strip_strings:
            return tok
        return _blank_preserving_newlines(tok)

    return pattern.sub(repl, code)


def prepare_code(code: str, style: str = "c") -> Tuple[str, str]:
    """
    Return (code_no_comments, code_no_comments_or_strings).

    Use `code_no_comments` for import regexes (which match quoted module names),
    and `code_no_comments_or_strings` for class/function/method regexes.
    """
    if style == "ruby":
        pattern = _HASH_COMMENT_TOKEN_RE
    elif style == "php":
        pattern = _PHP_TOKEN_RE
    else:
        pattern = _C_STYLE_TOKEN_RE

    no_comments = _strip(code, pattern, strip_strings=False)
    no_comments_or_strings = _strip(code, pattern, strip_strings=True)
    return no_comments, no_comments_or_strings


def count_code_lines(code: str) -> int:
    """Count non-empty lines of code."""
    return sum(1 for line in code.splitlines() if line.strip())


def strip_class_bodies_for_php_use(code: str) -> str:
    """
    Blank out brace-delimited class/trait/interface bodies so PHP `use Trait;`
    inside classes is not mistaken for a top-level namespace `use` import.
    """
    decl_re = re.compile(r"\b(?:abstract\s+|final\s+)?(?:class|interface|trait)\s+[A-Za-z0-9_]+")
    chars = list(code)
    n = len(chars)

    for m in decl_re.finditer(code):
        # Find opening brace '{' of this declaration (skip ';' forward decls)
        idx = m.end()
        while idx < n and chars[idx] not in "{;":
            idx += 1
        if idx >= n or chars[idx] != "{":
            continue
        depth = 0
        while idx < n:
            ch = chars[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    chars[idx] = " "
                    break
            if ch != "\n":
                chars[idx] = " "
            idx += 1

    return "".join(chars)
