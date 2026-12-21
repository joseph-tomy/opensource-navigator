"""
dependency_resolver.py

Provides language-agnostic dependency resolution for OpenSource Navigator.
Consumes ONLY the RepositoryIR Intermediate Representation, resolving local file dependencies,
external dependencies, class inheritance/interface relationships, and function/method call edges.
"""

from dataclasses import dataclass, field
from pathlib import Path
import posixpath
from typing import Dict, List, Optional, Set, Tuple

from ir.models import RepositoryIR, FileIR, SymbolIR
from ir.validators import validate_repository_ir


_KNOWN_SOURCE_EXTS: Set[str] = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".php", ".rb"}

_COMPATIBLE_EXTS_BY_LANG: Dict[str, List[str]] = {
    "Python": [".py"],
    "JavaScript": [".js", ".jsx", ".ts", ".tsx"],
    "TypeScript": [".ts", ".tsx", ".js", ".jsx"],
    "Java": [".java"],
    "Go": [".go"],
    "PHP": [".php"],
    "Ruby": [".rb"],
}

_INDEX_FILENAMES_BY_EXT: Dict[str, str] = {
    ".py": "__init__.py",
    ".js": "index.js",
    ".jsx": "index.jsx",
    ".ts": "index.ts",
    ".tsx": "index.tsx",
}


class DependencyResolutionError(Exception):
    """Base exception for Dependency Resolver errors."""

    pass


@dataclass
class DependencyEdge:
    """Represents a dependency relationship edge between two entities."""

    source_id: str
    source_name: str
    target_id: str
    target_name: str
    dependency_type: str  # "import_local", "import_external", "inherits_class", "implements_interface", "calls_function"
    import_id: Optional[str] = None


@dataclass
class FileDependencySummary:
    """Summary of resolved dependencies for a single source file."""

    file_id: str
    relative_path: str
    local_file_dependencies: List[str] = field(default_factory=list)
    external_module_dependencies: List[str] = field(default_factory=list)
    class_dependencies: List[str] = field(default_factory=list)
    function_dependencies: List[str] = field(default_factory=list)


@dataclass
class DependencyResolutionReport:
    """Complete dependency resolution report for the repository."""

    repository_id: str
    repository_name: str
    total_local_dependencies: int
    total_external_dependencies: int
    total_class_dependencies: int
    total_function_dependencies: int
    edges: List[DependencyEdge] = field(default_factory=list)
    file_summaries: List[FileDependencySummary] = field(default_factory=list)


def build_file_lookup_tables(
    files: List[FileIR],
) -> Tuple[Dict[str, FileIR], Dict[str, List[FileIR]]]:
    """Build normalized relative-path and filename-stem lookup tables for fast import resolution."""
    file_by_rel_path: Dict[str, FileIR] = {}
    file_by_stem: Dict[str, List[FileIR]] = {}

    for file_ir in files:
        norm_rel = file_ir.relative_path.replace("\\", "/")
        file_by_rel_path[norm_rel] = file_ir
        stem = Path(norm_rel).stem
        file_by_stem.setdefault(stem, []).append(file_ir)

    return file_by_rel_path, file_by_stem


def _expand_path_candidates(base_path: str, compatible_exts: List[str]) -> List[str]:
    """Expand a normalized path into exact + extension + package-index candidate paths."""
    norm = posixpath.normpath(base_path).lstrip("/")
    if not norm or norm == "." or norm.startswith(".."):
        return []

    candidates = [norm]
    _, ext = posixpath.splitext(norm)
    if ext.lower() not in _KNOWN_SOURCE_EXTS:
        for c_ext in compatible_exts:
            candidates.append(f"{norm}{c_ext}")
            idx_name = _INDEX_FILENAMES_BY_EXT.get(c_ext)
            if idx_name:
                candidates.append(f"{norm}/{idx_name}")
    return candidates


def resolve_local_import(
    source_file: FileIR,
    module: str,
    file_by_rel_path: Dict[str, FileIR],
    file_by_stem: Dict[str, List[FileIR]],
) -> Optional[FileIR]:
    """
    Resolve an import string to a local FileIR without cross-language stem collisions.

    Handles:
    - Exact repo-relative paths (e.g. 'php_app/Contracts.php')
    - Relative paths from source file dir (e.g. './utils', '../js_app/api', 'Contracts.php')
    - Slash package paths (e.g. 'go_app/models')
    - Dot-notation module paths (e.g. 'python_app.subpkg.deep.validator', 'java_app.Repository')
    - Language-scoped stem fallback for bare local imports (e.g. 'import utils')
    """
    mod_str = (module or "").strip().replace("\\", "/")
    if not mod_str:
        return None

    source_rel = source_file.relative_path.replace("\\", "/")
    source_dir = posixpath.dirname(source_rel)
    compatible_exts = _COMPATIBLE_EXTS_BY_LANG.get(source_file.language, [])
    compatible_ext_set = set(compatible_exts)

    candidate_bases: List[str] = []

    if mod_str.startswith("./") or mod_str.startswith("../"):
        # Explicit relative import (JS/TS/PHP/etc.) — resolve strictly from source_dir
        joined = posixpath.join(source_dir, mod_str) if source_dir else mod_str
        candidate_bases.append(joined)
    else:
        # 1. Exact path from repo root (e.g. 'go_app/models', 'js_app/api.js')
        candidate_bases.append(mod_str)

        # 2. Relative to source file's directory (e.g. PHP 'Contracts.php', Ruby 'logger')
        if source_dir:
            candidate_bases.append(posixpath.join(source_dir, mod_str))

        # 3. Dot-notation conversion (e.g. Python/Java 'python_app.auth', 'java_app.Repository')
        #    ONLY when it does not already end with a known source file extension.
        _, ext = posixpath.splitext(mod_str)
        if "." in mod_str and ext.lower() not in _KNOWN_SOURCE_EXTS:
            dot_as_path = mod_str.replace(".", "/")
            candidate_bases.append(dot_as_path)
            if source_dir:
                candidate_bases.append(posixpath.join(source_dir, dot_as_path))

    seen: Set[str] = set()
    for base in candidate_bases:
        for key in _expand_path_candidates(base, compatible_exts):
            if key in seen:
                continue
            seen.add(key)
            target = file_by_rel_path.get(key)
            if target is not None:
                return target

    # Language-scoped stem fallback for bare imports (no '/', not explicit relative)
    if "/" not in mod_str and not mod_str.startswith("."):
        _, ext = posixpath.splitext(mod_str)
        stem = Path(mod_str).stem if ext.lower() in _KNOWN_SOURCE_EXTS else mod_str
        matches = file_by_stem.get(stem, [])
        if matches:
            same_lang_matches = [
                f for f in matches
                if not compatible_ext_set or f.extension.lower() in compatible_ext_set
            ]
            # Prefer same directory, then unique same-language match
            for f in same_lang_matches:
                if posixpath.dirname(f.relative_path.replace("\\", "/")) == source_dir:
                    return f
            if len(same_lang_matches) == 1:
                return same_lang_matches[0]

    return None


def analyze(repo_ir: RepositoryIR, validate: bool = True) -> DependencyResolutionReport:
    """
    Resolve all relationships and dependencies across a RepositoryIR.

    Args:
        repo_ir (RepositoryIR): The complete repository Intermediate Representation.
        validate (bool): Whether to validate repo_ir before resolution.

    Returns:
        DependencyResolutionReport: Resolved dependency edges and file summaries.

    Raises:
        DependencyResolutionError: If repo_ir is invalid or malformed.
    """
    if not isinstance(repo_ir, RepositoryIR):
        raise DependencyResolutionError(f"Expected RepositoryIR instance, got '{type(repo_ir).__name__}'")

    if validate:
        try:
            validate_repository_ir(repo_ir)
        except Exception as e:
            raise DependencyResolutionError(f"Invalid RepositoryIR provided to Dependency Resolver: {e}") from e

    # Build fast lookup tables for resolution
    file_by_rel_path, file_by_stem = build_file_lookup_tables(repo_ir.files)
    symbol_by_qname: Dict[str, SymbolIR] = {}
    symbol_by_name: Dict[str, List[SymbolIR]] = {}

    for sym in repo_ir.symbols:
        symbol_by_qname[sym.qualified_name] = sym
        symbol_by_name.setdefault(sym.name, []).append(sym)

    edges: List[DependencyEdge] = []
    file_summaries: List[FileDependencySummary] = []

    total_local_deps = 0
    total_ext_deps = 0
    total_class_deps = 0
    total_func_deps = 0

    for file_ir in repo_ir.files:
        local_deps: Set[str] = set()
        ext_deps: Set[str] = set()
        cls_deps: Set[str] = set()
        fn_deps: Set[str] = set()

        # 1. Resolve Imports (Local vs External) — single source of truth
        for imp in file_ir.imports:
            module = imp.module
            target_file = resolve_local_import(file_ir, module, file_by_rel_path, file_by_stem)

            if target_file and target_file.id != file_ir.id:
                local_deps.add(target_file.relative_path)
                edges.append(
                    DependencyEdge(
                        source_id=file_ir.id,
                        source_name=file_ir.relative_path,
                        target_id=target_file.id,
                        target_name=target_file.relative_path,
                        dependency_type="import_local",
                        import_id=imp.id,
                    )
                )
            else:
                ext_deps.add(module)
                edges.append(
                    DependencyEdge(
                        source_id=file_ir.id,
                        source_name=file_ir.relative_path,
                        target_id=f"ext:{module}",
                        target_name=module,
                        dependency_type="import_external",
                        import_id=imp.id,
                    )
                )

        # 2. Resolve Class Inheritance & Interface Implementation
        for cls in file_ir.classes:
            for base in cls.base_classes:
                cls_deps.add(base)
                target_id = f"class:{base}"
                if base in symbol_by_name:
                    target_id = symbol_by_name[base][0].id

                edges.append(
                    DependencyEdge(
                        source_id=cls.id,
                        source_name=cls.qualified_name,
                        target_id=target_id,
                        target_name=base,
                        dependency_type="inherits_class",
                    )
                )

            for iface in cls.implemented_interfaces:
                cls_deps.add(iface)
                target_id = f"interface:{iface}"
                if iface in symbol_by_name:
                    target_id = symbol_by_name[iface][0].id

                edges.append(
                    DependencyEdge(
                        source_id=cls.id,
                        source_name=cls.qualified_name,
                        target_id=target_id,
                        target_name=iface,
                        dependency_type="implements_interface",
                    )
                )

        # 3. Resolve Function & Method Call Dependencies
        all_funcs_methods = list(file_ir.functions)
        for cls in file_ir.classes:
            all_funcs_methods.extend(cls.methods)

        for fn in all_funcs_methods:
            for call in fn.calls:
                fn_deps.add(call.callee)
                target_id = call.callee_id or f"func:{call.callee}"
                if not call.callee_id and call.callee in symbol_by_name:
                    target_id = symbol_by_name[call.callee][0].id

                edges.append(
                    DependencyEdge(
                        source_id=fn.id,
                        source_name=fn.qualified_name,
                        target_id=target_id,
                        target_name=call.callee,
                        dependency_type="calls_function",
                    )
                )

        total_local_deps += len(local_deps)
        total_ext_deps += len(ext_deps)
        total_class_deps += len(cls_deps)
        total_func_deps += len(fn_deps)

        file_summaries.append(
            FileDependencySummary(
                file_id=file_ir.id,
                relative_path=file_ir.relative_path,
                local_file_dependencies=sorted(list(local_deps)),
                external_module_dependencies=sorted(list(ext_deps)),
                class_dependencies=sorted(list(cls_deps)),
                function_dependencies=sorted(list(fn_deps)),
            )
        )

    return DependencyResolutionReport(
        repository_id=repo_ir.id,
        repository_name=repo_ir.repository_name,
        total_local_dependencies=total_local_deps,
        total_external_dependencies=total_ext_deps,
        total_class_dependencies=total_class_deps,
        total_function_dependencies=total_func_deps,
        edges=edges,
        file_summaries=file_summaries,
    )


# Alias for backwards compatibility
resolve_dependencies = analyze