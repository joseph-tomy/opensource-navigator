"""
dependency_resolver.py

Provides language-agnostic dependency resolution for OpenSource Navigator.
Consumes ONLY the RepositoryIR Intermediate Representation, resolving local file dependencies,
external dependencies, class inheritance/interface relationships, and function/method call edges.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

from ir.models import RepositoryIR, FileIR, SymbolIR
from ir.validators import validate_repository_ir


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


def analyze(repo_ir: RepositoryIR) -> DependencyResolutionReport:
    """
    Resolve all relationships and dependencies across a RepositoryIR.

    Args:
        repo_ir (RepositoryIR): The complete repository Intermediate Representation.

    Returns:
        DependencyResolutionReport: Resolved dependency edges and file summaries.

    Raises:
        DependencyResolutionError: If repo_ir is invalid or malformed.
    """
    if not isinstance(repo_ir, RepositoryIR):
        raise DependencyResolutionError(f"Expected RepositoryIR instance, got '{type(repo_ir).__name__}'")

    try:
        validate_repository_ir(repo_ir)
    except Exception as e:
        raise DependencyResolutionError(f"Invalid RepositoryIR provided to Dependency Resolver: {e}") from e

    # Build symbol lookup tables for fast resolution
    file_by_rel_path: Dict[str, FileIR] = {}
    file_by_stem: Dict[str, FileIR] = {}
    symbol_by_qname: Dict[str, SymbolIR] = {}
    symbol_by_name: Dict[str, List[SymbolIR]] = {}

    for file_ir in repo_ir.files:
        file_by_rel_path[file_ir.relative_path] = file_ir
        stem = Path(file_ir.relative_path).stem
        file_by_stem[stem] = file_ir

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

        # 1. Resolve Imports (Local vs External)
        for imp in file_ir.imports:
            module = imp.module
            module_stem = Path(module).stem

            target_file: Optional[FileIR] = None
            if module in file_by_rel_path:
                target_file = file_by_rel_path[module]
            elif module_stem in file_by_stem:
                target_file = file_by_stem[module_stem]

            if target_file and target_file.id != file_ir.id:
                local_deps.add(target_file.relative_path)
                edges.append(
                    DependencyEdge(
                        source_id=file_ir.id,
                        source_name=file_ir.relative_path,
                        target_id=target_file.id,
                        target_name=target_file.relative_path,
                        dependency_type="import_local",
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