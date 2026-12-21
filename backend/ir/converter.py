"""
converter.py

Converts raw language-specific parser outputs (Python, Java, JavaScript, TypeScript,
Go, PHP, Ruby) into the unified, language-agnostic Intermediate Representation (IR).

Produces FileIR and RepositoryIR objects equipped with unique IDs, qualified names,
parent references, relative paths, and a unified SymbolIR symbol table.
"""

import hashlib
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from config import get_language_for_extension
from ir.models import (
    CallIR,
    ClassIR,
    CommentIR,
    FileIR,
    FunctionIR,
    ImportIR,
    InterfaceIR,
    MetadataIR,
    MethodIR,
    ParameterIR,
    RepositoryIR,
    SymbolIR,
    VariableIR,
    Visibility,
)
from ir.validators import _assert_non_empty_str, validate_file_ir, validate_symbol_ir


LANGUAGE_EXTENSION_MAP: Dict[str, str] = {
    ext: get_language_for_extension(ext, normalize_react=True)
    for ext in (".py", ".java", ".js", ".jsx", ".ts", ".tsx", ".go", ".php", ".rb")
}


def _generate_id(prefix: str, unique_key: str) -> str:
    """Generate a deterministic, short unique identifier."""
    digest = hashlib.sha256(unique_key.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{digest}"


def _get_relative_path(file_path: str, repo_root: Optional[str] = None) -> str:
    """Calculate normalized relative path from repo_root."""
    abs_file = Path(file_path).resolve()
    if repo_root:
        abs_root = Path(repo_root).resolve()
        try:
            return str(abs_file.relative_to(abs_root)).replace("\\", "/")
        except ValueError:
            pass
    return str(abs_file.name)


def _convert_params(raw_params: Any) -> List[ParameterIR]:
    params: List[ParameterIR] = []
    if not isinstance(raw_params, list):
        return params
    for p in raw_params:
        if isinstance(p, str):
            params.append(ParameterIR(name=p))
        elif isinstance(p, dict) and p.get("name"):
            params.append(
                ParameterIR(
                    name=p["name"],
                    type_annotation=p.get("type_annotation"),
                    default_value=p.get("default_value"),
                )
            )
    return params


def _convert_calls(raw_calls: Any, caller_id: str, caller_qname: str) -> List[CallIR]:
    calls: List[CallIR] = []
    if not isinstance(raw_calls, list):
        return calls
    for idx, c in enumerate(raw_calls):
        if isinstance(c, str) and c:
            callee = c
            line_no = None
            callee_id = None
        elif isinstance(c, dict) and c.get("callee"):
            callee = c["callee"]
            line_no = c.get("line_number")
            callee_id = c.get("callee_id")
        else:
            continue
        call_id = _generate_id("call", f"{caller_qname}:{idx}:{callee}:{line_no}")
        calls.append(
            CallIR(
                id=call_id,
                caller=caller_qname,
                callee=callee,
                caller_id=caller_id,
                callee_id=callee_id,
                line_number=line_no,
            )
        )
    return calls


def convert_to_ir(
    raw_data: Dict[str, Any],
    file_path: str,
    repo_root: Optional[str] = None,
    file_size: Optional[int] = None,
) -> Tuple[FileIR, List[SymbolIR]]:
    """
    Convert raw parser dictionary output into a unified FileIR instance and its SymbolIR entries.

    Args:
        raw_data (Dict[str, Any]): Dictionary returned by any language AST parser.
        file_path (str): Absolute or relative file path.
        repo_root (Optional[str]): Root directory of the repository for relative path calculations.

    Returns:
        Tuple[FileIR, List[SymbolIR]]: The converted FileIR object and associated symbols.
    """
    path_obj = Path(file_path)
    ext = path_obj.suffix.lower()
    language = get_language_for_extension(ext, normalize_react=True)

    rel_path = _get_relative_path(file_path, repo_root)
    file_id = _generate_id("file", rel_path)

    symbols: List[SymbolIR] = []

    # 1. Convert Imports
    imports_ir: List[ImportIR] = []
    raw_imports = raw_data.get("imports", [])
    for idx, imp in enumerate(raw_imports):
        imp_id = _generate_id("imp", f"{rel_path}:{idx}:{imp}")
        if isinstance(imp, str):
            imports_ir.append(ImportIR(id=imp_id, module=imp))
        elif isinstance(imp, dict):
            imports_ir.append(
                ImportIR(
                    id=imp_id,
                    module=imp.get("module", ""),
                    symbol=imp.get("symbol"),
                    alias=imp.get("alias"),
                    is_relative=imp.get("is_relative", False),
                )
            )

    # Helper for module qualified prefix (strip extension safely, NOT rstrip char set)
    module_prefix = rel_path.removesuffix(ext).replace("/", ".") if ext else rel_path.replace("/", ".")

    # 2. Convert Classes
    classes_ir: List[ClassIR] = []
    raw_classes = raw_data.get("classes", [])
    for cls in raw_classes:
        cls_name = cls if isinstance(cls, str) else cls.get("name", "")
        if not cls_name:
            continue

        q_name = f"{module_prefix}.{cls_name}"
        cls_id = _generate_id("class", q_name)

        methods_ir: List[MethodIR] = []
        cls_bases: List[str] = []
        cls_ifaces: List[str] = []
        cls_doc: Optional[str] = None
        cls_start: Optional[int] = None
        cls_end: Optional[int] = None
        if isinstance(cls, dict):
            cls_bases = list(cls.get("base_classes", []))
            cls_ifaces = list(cls.get("implemented_interfaces", []))
            cls_doc = cls.get("docstring")
            cls_start = cls.get("start_line")
            cls_end = cls.get("end_line")
            for m in cls.get("methods", []):
                m_name = m if isinstance(m, str) else m.get("name", "")
                if not m_name:
                    continue
                m_qname = f"{q_name}.{m_name}"
                m_id = _generate_id("method", m_qname)
                m_vis_str = m.get("visibility", "public") if isinstance(m, dict) else "public"
                try:
                    m_vis = Visibility(m_vis_str)
                except ValueError:
                    m_vis = Visibility.PUBLIC

                m_params = _convert_params(m.get("parameters", [])) if isinstance(m, dict) else []
                m_calls = _convert_calls(m.get("calls", []), m_id, m_qname) if isinstance(m, dict) else []
                m_doc = m.get("docstring") if isinstance(m, dict) else None
                m_start = m.get("start_line") if isinstance(m, dict) else None
                m_end = m.get("end_line") if isinstance(m, dict) else None

                method_ir = MethodIR(
                    id=m_id,
                    name=m_name,
                    qualified_name=m_qname,
                    parent_file=rel_path,
                    parent_class=cls_name,
                    parameters=m_params,
                    calls=m_calls,
                    visibility=m_vis,
                    docstring=m_doc,
                    start_line=m_start,
                    end_line=m_end,
                )
                methods_ir.append(method_ir)
                symbols.append(
                    SymbolIR(
                        id=m_id,
                        name=m_name,
                        qualified_name=m_qname,
                        symbol_type="method",
                        file=rel_path,
                        line=m_start,
                    )
                )

        class_ir = ClassIR(
            id=cls_id,
            name=cls_name,
            qualified_name=q_name,
            parent_file=rel_path,
            base_classes=cls_bases,
            implemented_interfaces=cls_ifaces,
            methods=methods_ir,
            docstring=cls_doc,
            start_line=cls_start,
            end_line=cls_end,
        )
        classes_ir.append(class_ir)
        symbols.append(
            SymbolIR(
                id=cls_id,
                name=cls_name,
                qualified_name=q_name,
                symbol_type="class",
                file=rel_path,
                line=cls_start,
            )
        )

    # 3. Convert Interfaces
    interfaces_ir: List[InterfaceIR] = []
    raw_interfaces = raw_data.get("interfaces", [])
    for iface in raw_interfaces:
        iface_name = iface if isinstance(iface, str) else iface.get("name", "")
        if not iface_name:
            continue

        q_name = f"{module_prefix}.{iface_name}"
        iface_id = _generate_id("iface", q_name)
        iface_start = iface.get("start_line") if isinstance(iface, dict) else None
        iface_end = iface.get("end_line") if isinstance(iface, dict) else None

        interface_ir = InterfaceIR(
            id=iface_id,
            name=iface_name,
            qualified_name=q_name,
            parent_file=rel_path,
            start_line=iface_start,
            end_line=iface_end,
        )
        interfaces_ir.append(interface_ir)
        symbols.append(
            SymbolIR(
                id=iface_id,
                name=iface_name,
                qualified_name=q_name,
                symbol_type="interface",
                file=rel_path,
                line=iface_start,
            )
        )

    # 4. Convert Standalone Functions
    functions_ir: List[FunctionIR] = []
    raw_functions = raw_data.get("functions", [])
    for fn in raw_functions:
        fn_name = fn if isinstance(fn, str) else fn.get("name", "")
        if not fn_name:
            continue

        q_name = f"{module_prefix}.{fn_name}"
        fn_id = _generate_id("func", q_name)

        fn_vis_str = fn.get("visibility", "public") if isinstance(fn, dict) else "public"
        try:
            fn_vis = Visibility(fn_vis_str)
        except ValueError:
            fn_vis = Visibility.PUBLIC

        fn_params = _convert_params(fn.get("parameters", [])) if isinstance(fn, dict) else []
        fn_calls = _convert_calls(fn.get("calls", []), fn_id, q_name) if isinstance(fn, dict) else []
        fn_doc = fn.get("docstring") if isinstance(fn, dict) else None
        fn_start = fn.get("start_line") if isinstance(fn, dict) else None
        fn_end = fn.get("end_line") if isinstance(fn, dict) else None

        function_ir = FunctionIR(
            id=fn_id,
            name=fn_name,
            qualified_name=q_name,
            parent_file=rel_path,
            parameters=fn_params,
            calls=fn_calls,
            visibility=fn_vis,
            docstring=fn_doc,
            start_line=fn_start,
            end_line=fn_end,
        )
        functions_ir.append(function_ir)
        symbols.append(
            SymbolIR(
                id=fn_id,
                name=fn_name,
                qualified_name=q_name,
                symbol_type="function",
                file=rel_path,
                line=fn_start,
            )
        )

    # 5. Metadata
    loc = raw_data.get("metadata", {}).get("lines_of_code", 0) if isinstance(raw_data.get("metadata"), dict) else 0
    if file_size is None:
        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0

    metadata = MetadataIR(
        lines_of_code=loc,
        language=language,
        size_bytes=file_size,
    )

    file_ir = FileIR(
        id=file_id,
        path=str(path_obj),
        relative_path=rel_path,
        name=path_obj.name,
        extension=ext,
        language=language,
        imports=imports_ir,
        classes=classes_ir,
        interfaces=interfaces_ir,
        functions=functions_ir,
        metadata=metadata,
    )

    validate_file_ir(file_ir)
    return file_ir, symbols


def convert_repo_to_ir(
    parsed_files: List[Tuple[str, Dict[str, Any]]],
    repository_name: str,
    repository_path: str,
    file_sizes: Optional[Dict[str, int]] = None,
) -> RepositoryIR:
    """
    Convert a collection of parsed file reports into a complete RepositoryIR.

    Args:
        parsed_files (List[Tuple[str, Dict[str, Any]]]): List of (file_path, raw_parser_output) tuples.
        repository_name (str): Name of the repository.
        repository_path (str): Root directory path of the repository.
        file_sizes (Optional[Dict[str, int]]): Pre-fetched file sizes keyed by path to skip extra stat calls.

    Returns:
        RepositoryIR: Validated complete repository IR object.
    """
    resolved_repo_path = str(Path(repository_path).resolve()) if repository_path else ""
    repo_id = _generate_id("repo", f"{repository_name}:{resolved_repo_path}")
    file_irs: List[FileIR] = []
    all_symbols: List[SymbolIR] = []
    language_summary: Dict[str, int] = {}

    for file_path, raw_report in parsed_files:
        known_size = file_sizes.get(file_path) if file_sizes else None
        file_ir, symbols = convert_to_ir(
            raw_report, file_path, repo_root=repository_path, file_size=known_size
        )
        file_irs.append(file_ir)
        all_symbols.extend(symbols)

        lang = file_ir.language
        language_summary[lang] = language_summary.get(lang, 0) + 1

    repo_ir = RepositoryIR(
        id=repo_id,
        repository_name=repository_name,
        repository_path=repository_path,
        language_summary=language_summary,
        files=file_irs,
        symbols=all_symbols,
        metadata=MetadataIR(language="Multi-Language"),
    )

    # Each FileIR was already validated inside convert_to_ir; validate top-level fields & symbols only
    _assert_non_empty_str("RepositoryIR", "id", repo_ir.id)
    _assert_non_empty_str("RepositoryIR", "repository_name", repo_ir.repository_name, repo_ir.id)
    _assert_non_empty_str("RepositoryIR", "repository_path", repo_ir.repository_path, repo_ir.id)
    for symbol_ir in repo_ir.symbols:
        validate_symbol_ir(symbol_ir)
    return repo_ir
