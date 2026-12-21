"""
code_chunk_generator.py

Symbol-Aware Code Chunk Generator for OpenSource Navigator.

Consumes a RepositoryIR Intermediate Representation and extracts precise,
symbol-based code chunks (Function, Class, Method, Interface) with exact file paths,
line numbers, source code snippets, and metadata.
"""

import hashlib
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from ir.models import (
    ClassIR,
    FileIR,
    FunctionIR,
    InterfaceIR,
    MethodIR,
    RepositoryIR,
)


@dataclass
class CodeChunk:
    """
    Structured representation of a symbol-aware code chunk.
    """

    chunk_id: str
    file_path: str
    symbol_name: str
    symbol_type: str  # "class", "method", "function", "interface"
    code: str
    language: str
    start_line: int
    end_line: int
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk object to JSON-serializable dictionary."""
        d = asdict(self)
        d["file"] = self.file_path
        d["symbol"] = self.symbol_name
        d["type"] = self.symbol_type
        return d



def _generate_chunk_id(file_path: str, symbol_name: str, start_line: int) -> str:
    """Generate a deterministic chunk ID based on file path, symbol, and line numbers."""
    raw = f"{file_path}:{symbol_name}:{start_line}"
    return f"chunk_{hashlib.md5(raw.encode('utf-8')).hexdigest()[:12]}"


def _read_file_lines(abs_repo_path: Optional[str], rel_file_path: str) -> List[str]:
    """Read lines of a file safely with fallback character encodings."""
    if not abs_repo_path:
        full_path = Path(rel_file_path)
    else:
        full_path = Path(abs_repo_path) / rel_file_path

    if not full_path.exists() or not full_path.is_file():
        return []

    for encoding in ["utf-8", "utf-8-sig", "latin-1", "cp1252"]:
        try:
            with open(full_path, "r", encoding=encoding, errors="replace") as f:
                return f.readlines()
        except Exception:
            continue
    return []


def extract_code_snippet(file_lines: List[str], start_line: Optional[int], end_line: Optional[int]) -> str:
    """Extract code lines between start_line and end_line (1-indexed)."""
    if not file_lines:
        return ""

    s_line = start_line if (start_line is not None and start_line > 0) else 1
    e_line = end_line if (end_line is not None and end_line > 0) else len(file_lines)

    s_idx = max(0, s_line - 1)
    e_idx = min(len(file_lines), e_line)

    if s_idx >= len(file_lines):
        return ""

    snippet_lines = file_lines[s_idx:e_idx]
    return "".join(snippet_lines).strip()


def _find_symbol_span(
    file_lines: List[str],
    symbol_name: str,
    symbol_type: str,
    start_line: Optional[int],
    end_line: Optional[int],
) -> tuple[int, int]:
    """Return a sensible (start_line, end_line) span when parsers omit line metadata."""
    if not file_lines:
        return (start_line or 1, end_line or start_line or 1)

    if start_line is not None and end_line is not None and end_line >= start_line:
        return (start_line, end_line)

    if start_line is not None:
        return (start_line, min(len(file_lines), start_line + 14))

    # Locate the declaration line for symbol_name if line numbers were not supplied
    short_name = symbol_name.split(".")[-1]
    escaped = re.escape(short_name)
    if symbol_type == "class":
        pattern = re.compile(rf"\b(class|struct|enum|module|trait)\s+{escaped}\b")
    elif symbol_type == "interface":
        pattern = re.compile(rf"\b(interface|type)\s+{escaped}\b")
    else:
        pattern = re.compile(rf"\b(def|function|func)\s+(?:self\.)?{escaped}\b|\b(const|let|var)\s+{escaped}\s*=")

    for idx, line in enumerate(file_lines, start=1):
        if pattern.search(line):
            return (idx, min(len(file_lines), idx + 14))

    return (1, min(len(file_lines), 20))


def generate_code_chunks(repo_ir: RepositoryIR) -> List[CodeChunk]:
    """
    Generate symbol-aware code chunks from a RepositoryIR instance.

    Args:
        repo_ir (RepositoryIR): The repository IR.

    Returns:
        List[CodeChunk]: Extracted code chunks for Classes, Methods, Functions, and Interfaces.
    """
    chunks: List[CodeChunk] = []

    for file_ir in repo_ir.files:
        file_lines = _read_file_lines(repo_ir.repository_path, file_ir.relative_path)

        # 1. Extract Class Chunks
        for cls in file_ir.classes:
            s_line, e_line = _find_symbol_span(file_lines, cls.name, "class", cls.start_line, cls.end_line)
            code_text = extract_code_snippet(file_lines, s_line, e_line)
            chunk = CodeChunk(
                chunk_id=_generate_chunk_id(file_ir.relative_path, cls.name, s_line),
                file_path=file_ir.relative_path,
                symbol_name=cls.name,
                symbol_type="class",
                code=code_text,
                language=file_ir.language,
                start_line=s_line,
                end_line=e_line,
                metadata={
                    "docstring": cls.docstring,
                    "methods_count": len(cls.methods),
                    "qualified_name": cls.qualified_name,
                },
            )
            chunks.append(chunk)

            # 2. Extract Method Chunks inside Classes (e.g. AuthService.login)
            for m in cls.methods:
                method_symbol = f"{cls.name}.{m.name}"
                ms_line, me_line = _find_symbol_span(file_lines, method_symbol, "method", m.start_line, m.end_line)
                m_code_text = extract_code_snippet(file_lines, ms_line, me_line)
                m_chunk = CodeChunk(
                    chunk_id=_generate_chunk_id(file_ir.relative_path, method_symbol, ms_line),
                    file_path=file_ir.relative_path,
                    symbol_name=method_symbol,
                    symbol_type="method",
                    code=m_code_text,
                    language=file_ir.language,
                    start_line=ms_line,
                    end_line=me_line,
                    metadata={
                        "parent_class": cls.name,
                        "visibility": m.visibility.value if hasattr(m.visibility, "value") else str(m.visibility),
                        "qualified_name": m.qualified_name,
                        "calls_count": len(m.calls),
                    },
                )
                chunks.append(m_chunk)

        # 3. Extract Standalone Function Chunks
        for fn in file_ir.functions:
            fns_line, fne_line = _find_symbol_span(file_lines, fn.name, "function", fn.start_line, fn.end_line)
            fn_code_text = extract_code_snippet(file_lines, fns_line, fne_line)
            fn_chunk = CodeChunk(
                chunk_id=_generate_chunk_id(file_ir.relative_path, fn.name, fns_line),
                file_path=file_ir.relative_path,
                symbol_name=fn.name,
                symbol_type="function",
                code=fn_code_text,
                language=file_ir.language,
                start_line=fns_line,
                end_line=fne_line,
                metadata={
                    "docstring": fn.docstring,
                    "qualified_name": fn.qualified_name,
                    "calls_count": len(fn.calls),
                },
            )
            chunks.append(fn_chunk)

        # 4. Extract Interface Chunks
        for iface in file_ir.interfaces:
            ifs_line, ife_line = _find_symbol_span(file_lines, iface.name, "interface", iface.start_line, iface.end_line)
            iface_code_text = extract_code_snippet(file_lines, ifs_line, ife_line)
            iface_chunk = CodeChunk(
                chunk_id=_generate_chunk_id(file_ir.relative_path, iface.name, ifs_line),
                file_path=file_ir.relative_path,
                symbol_name=iface.name,
                symbol_type="interface",
                code=iface_code_text,
                language=file_ir.language,
                start_line=ifs_line,
                end_line=ife_line,
                metadata={
                    "qualified_name": iface.qualified_name,
                    "methods_count": len(iface.methods),
                },
            )
            chunks.append(iface_chunk)

    return chunks
