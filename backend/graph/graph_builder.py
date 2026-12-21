"""
graph_builder.py

Constructs a RepositoryGraph from a RepositoryIR Intermediate Representation.

Populates nodes (Repository, File, Class, Interface, Function, Method, Variable, Import)
and relationship edges (CONTAINS, DECLARES, IMPORTS, INHERITS, IMPLEMENTS, CALLS, DEPENDS_ON).
Handles dot-notation Python/Java module path resolutions to connect cross-file dependencies accurately.
"""

import hashlib
from typing import Any, Dict, List, Optional, Set

from analyzers.dependency_resolver import (
    build_file_lookup_tables,
    resolve_local_import,
)
from graph.edge import EdgeType, GraphEdge
from graph.graph import RepositoryGraph
from graph.node import GraphNode, NodeType
from ir.models import (
    ClassIR,
    FileIR,
    FunctionIR,
    ImportIR,
    InterfaceIR,
    MethodIR,
    RepositoryIR,
    SymbolIR,
    VariableIR,
)
from ir.validators import validate_repository_ir


class GraphBuilderError(Exception):
    """Base exception for GraphBuilder errors."""

    pass


class GraphBuilder:
    """
    Builder class that consumes a RepositoryIR and populates a RepositoryGraph instance.
    """

    def __init__(self):
        self._graph = RepositoryGraph()
        self._node_ids: Set[str] = set()
        self._edge_ids: Set[str] = set()

    def _add_node_if_absent(self, node: GraphNode) -> None:
        """Helper to add a node only if it hasn't been added yet."""
        if node.id not in self._node_ids:
            self._graph.add_node(node)
            self._node_ids.add(node.id)

    def _add_edge_if_absent(self, edge: GraphEdge) -> None:
        """Helper to add an edge only if source, target, and edge ID are valid."""
        if edge.id not in self._edge_ids and self._graph.contains_node(edge.source) and self._graph.contains_node(edge.target):
            self._graph.add_edge(edge)
            self._edge_ids.add(edge.id)

    def build(
        self,
        repo_ir: RepositoryIR,
        dependency_report: Optional[Any] = None,
        validate: bool = True,
    ) -> RepositoryGraph:
        """
        Build a RepositoryGraph from a RepositoryIR.

        Args:
            repo_ir (RepositoryIR): The repository Intermediate Representation.
            dependency_report (Optional[DependencyResolutionReport]): Pre-resolved
                dependencies to reuse so imports are not resolved twice.
            validate (bool): Whether to validate repo_ir before building.

        Returns:
            RepositoryGraph: The populated directed Repository Knowledge Graph.

        Raises:
            GraphBuilderError: If repo_ir is invalid or malformed.
        """
        if not isinstance(repo_ir, RepositoryIR):
            raise GraphBuilderError(f"Expected RepositoryIR, got '{type(repo_ir).__name__}'")

        if validate:
            try:
                validate_repository_ir(repo_ir)
            except Exception as e:
                raise GraphBuilderError(f"Invalid RepositoryIR provided to GraphBuilder: {e}") from e

        # 1. Add Repository Root Node
        repo_node = GraphNode(
            id=repo_ir.id,
            name=repo_ir.repository_name,
            qualified_name=repo_ir.repository_name,
            node_type=NodeType.REPOSITORY,
            language="Multi-Language",
            relative_path="",
            metadata={"repository_path": repo_ir.repository_path},
        )
        self._add_node_if_absent(repo_node)

        # Build fast lookup tables only when no pre-resolved dependency report is passed
        file_map_by_rel_path: Dict[str, FileIR] = {}
        file_map_by_stem: Dict[str, List[FileIR]] = {}
        resolved_import_targets: Dict[str, str] = {}
        if dependency_report is not None:
            for dep_edge in getattr(dependency_report, "edges", []):
                if dep_edge.dependency_type == "import_local" and getattr(dep_edge, "import_id", None):
                    resolved_import_targets[dep_edge.import_id] = dep_edge.target_id
        else:
            file_map_by_rel_path, file_map_by_stem = build_file_lookup_tables(repo_ir.files)

        # PASS 1: Add ALL Nodes first
        for file_ir in repo_ir.files:
            file_node = GraphNode(
                id=file_ir.id,
                name=file_ir.name,
                qualified_name=file_ir.relative_path,
                node_type=NodeType.FILE,
                language=file_ir.language,
                relative_path=file_ir.relative_path,
                metadata={"extension": file_ir.extension, "lines_of_code": file_ir.metadata.lines_of_code if file_ir.metadata else 0},
            )
            self._add_node_if_absent(file_node)

            for imp in file_ir.imports:
                imp_node = GraphNode(
                    id=imp.id,
                    name=imp.module,
                    qualified_name=f"{file_ir.relative_path}:import:{imp.module}",
                    node_type=NodeType.IMPORT,
                    language=file_ir.language,
                    relative_path=file_ir.relative_path,
                )
                self._add_node_if_absent(imp_node)

            for cls in file_ir.classes:
                cls_node = GraphNode(
                    id=cls.id,
                    name=cls.name,
                    qualified_name=cls.qualified_name,
                    node_type=NodeType.CLASS,
                    language=file_ir.language,
                    relative_path=file_ir.relative_path,
                    line_number=cls.start_line,
                    metadata={"docstring": cls.docstring},
                )
                self._add_node_if_absent(cls_node)

                for m in cls.methods:
                    m_node = GraphNode(
                        id=m.id,
                        name=m.name,
                        qualified_name=m.qualified_name,
                        node_type=NodeType.METHOD,
                        language=file_ir.language,
                        relative_path=file_ir.relative_path,
                        line_number=m.start_line,
                        metadata={"visibility": m.visibility.value if hasattr(m.visibility, "value") else str(m.visibility)},
                    )
                    self._add_node_if_absent(m_node)

            for iface in file_ir.interfaces:
                iface_node = GraphNode(
                    id=iface.id,
                    name=iface.name,
                    qualified_name=iface.qualified_name,
                    node_type=NodeType.INTERFACE,
                    language=file_ir.language,
                    relative_path=file_ir.relative_path,
                    line_number=iface.start_line,
                )
                self._add_node_if_absent(iface_node)

            for fn in file_ir.functions:
                fn_node = GraphNode(
                    id=fn.id,
                    name=fn.name,
                    qualified_name=fn.qualified_name,
                    node_type=NodeType.FUNCTION,
                    language=file_ir.language,
                    relative_path=file_ir.relative_path,
                    line_number=fn.start_line,
                    metadata={"docstring": fn.docstring},
                )
                self._add_node_if_absent(fn_node)

        # Build scoped symbol lookup tables (by name, and by (file_id, name))
        symbol_by_name: Dict[str, List[SymbolIR]] = {}
        file_id_by_rel_path: Dict[str, str] = {
            f.relative_path.replace("\\", "/"): f.id for f in repo_ir.files
        }
        symbol_ids_by_file_and_name: Dict[tuple[str, str], List[str]] = {}
        for sym in repo_ir.symbols:
            symbol_by_name.setdefault(sym.name, []).append(sym)
            norm_sym_file = sym.file.replace("\\", "/")
            sym_file_id = file_id_by_rel_path.get(norm_sym_file)
            if sym_file_id:
                symbol_ids_by_file_and_name.setdefault((sym_file_id, sym.name), []).append(sym.id)

        def _resolve_symbol_target(
            name: str,
            source_id: str,
            current_file_id: str,
            imported_file_ids: List[str],
        ) -> Optional[str]:
            # 1. Prefer symbol declared in the same file
            for cand_id in symbol_ids_by_file_and_name.get((current_file_id, name), []):
                if cand_id != source_id and self._graph.contains_node(cand_id):
                    return cand_id
            # 2. Next prefer symbols in directly imported local files
            for imp_fid in imported_file_ids:
                for cand_id in symbol_ids_by_file_and_name.get((imp_fid, name), []):
                    if cand_id != source_id and self._graph.contains_node(cand_id):
                        return cand_id
            # 3. Fallback ONLY when globally unambiguous (skip ambiguous names like 'get', 'init', 'main')
            global_matches = [
                s.id for s in symbol_by_name.get(name, [])
                if s.id != source_id and self._graph.contains_node(s.id)
            ]
            if len(global_matches) == 1:
                return global_matches[0]
            return None

        # PASS 2: Add Edges with resolved dependencies, inheritance, and calls
        for file_ir in repo_ir.files:
            # Repository CONTAINS File
            self._add_edge_if_absent(
                GraphEdge(
                    id=f"edge_{repo_ir.id}_contains_{file_ir.id}",
                    source=repo_ir.id,
                    target=file_ir.id,
                    relationship_type=EdgeType.CONTAINS,
                )
            )

            # Process Imports
            imported_file_ids: List[str] = []
            for imp in file_ir.imports:
                self._add_edge_if_absent(
                    GraphEdge(
                        id=f"edge_{file_ir.id}_contains_{imp.id}",
                        source=file_ir.id,
                        target=imp.id,
                        relationship_type=EdgeType.CONTAINS,
                    )
                )

                if dependency_report is not None:
                    target_file_id = resolved_import_targets.get(imp.id)
                else:
                    target_file = resolve_local_import(
                        file_ir, imp.module, file_map_by_rel_path, file_map_by_stem
                    )
                    target_file_id = target_file.id if target_file else None

                if target_file_id and target_file_id != file_ir.id:
                    if target_file_id not in imported_file_ids:
                        imported_file_ids.append(target_file_id)
                    # File IMPORTS target file
                    self._add_edge_if_absent(
                        GraphEdge(
                            id=f"edge_{file_ir.id}_imports_{target_file_id}",
                            source=file_ir.id,
                            target=target_file_id,
                            relationship_type=EdgeType.IMPORTS,
                        )
                    )
                    # Import node IMPORTS target file
                    self._add_edge_if_absent(
                        GraphEdge(
                            id=f"edge_{imp.id}_imports_{target_file_id}",
                            source=imp.id,
                            target=target_file_id,
                            relationship_type=EdgeType.IMPORTS,
                        )
                    )

            # Process Classes
            for cls in file_ir.classes:
                self._add_edge_if_absent(
                    GraphEdge(
                        id=f"edge_{file_ir.id}_contains_{cls.id}",
                        source=file_ir.id,
                        target=cls.id,
                        relationship_type=EdgeType.CONTAINS,
                    )
                )

                for base in cls.base_classes:
                    target_id = _resolve_symbol_target(base, cls.id, file_ir.id, imported_file_ids)
                    if target_id:
                        self._add_edge_if_absent(
                            GraphEdge(
                                id=f"edge_{cls.id}_inherits_{target_id}",
                                source=cls.id,
                                target=target_id,
                                relationship_type=EdgeType.INHERITS,
                            )
                        )

                for iface in cls.implemented_interfaces:
                    target_id = _resolve_symbol_target(iface, cls.id, file_ir.id, imported_file_ids)
                    if target_id:
                        self._add_edge_if_absent(
                            GraphEdge(
                                id=f"edge_{cls.id}_implements_{target_id}",
                                source=cls.id,
                                target=target_id,
                                relationship_type=EdgeType.IMPLEMENTS,
                            )
                        )

                for m in cls.methods:
                    self._add_edge_if_absent(
                        GraphEdge(
                            id=f"edge_{cls.id}_contains_{m.id}",
                            source=cls.id,
                            target=m.id,
                            relationship_type=EdgeType.CONTAINS,
                        )
                    )

                    for call in m.calls:
                        callee_id = (
                            call.callee_id
                            if (call.callee_id and self._graph.contains_node(call.callee_id))
                            else _resolve_symbol_target(call.callee, m.id, file_ir.id, imported_file_ids)
                        )
                        if callee_id:
                            self._add_edge_if_absent(
                                GraphEdge(
                                    id=f"edge_{m.id}_calls_{callee_id}",
                                    source=m.id,
                                    target=callee_id,
                                    relationship_type=EdgeType.CALLS,
                                )
                            )

            # Process Interfaces
            for iface in file_ir.interfaces:
                self._add_edge_if_absent(
                    GraphEdge(
                        id=f"edge_{file_ir.id}_contains_{iface.id}",
                        source=file_ir.id,
                        target=iface.id,
                        relationship_type=EdgeType.CONTAINS,
                    )
                )

            # Process Standalone Functions
            for fn in file_ir.functions:
                self._add_edge_if_absent(
                    GraphEdge(
                        id=f"edge_{file_ir.id}_contains_{fn.id}",
                        source=file_ir.id,
                        target=fn.id,
                        relationship_type=EdgeType.CONTAINS,
                    )
                )

                for call in fn.calls:
                    callee_id = (
                        call.callee_id
                        if (call.callee_id and self._graph.contains_node(call.callee_id))
                        else _resolve_symbol_target(call.callee, fn.id, file_ir.id, imported_file_ids)
                    )
                    if callee_id:
                        self._add_edge_if_absent(
                            GraphEdge(
                                id=f"edge_{fn.id}_calls_{callee_id}",
                                source=fn.id,
                                target=callee_id,
                                relationship_type=EdgeType.CALLS,
                            )
                        )

        return self._graph


def build_repository_graph(
    repo_ir: RepositoryIR,
    dependency_report: Optional[Any] = None,
    validate: bool = True,
) -> RepositoryGraph:
    """Helper function to build a RepositoryGraph from RepositoryIR."""
    builder = GraphBuilder()
    return builder.build(repo_ir, dependency_report=dependency_report, validate=validate)
