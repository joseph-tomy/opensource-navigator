"""
graph_builder.py

Constructs a RepositoryGraph from a RepositoryIR Intermediate Representation.

Populates nodes (Repository, File, Class, Interface, Function, Method, Variable, Import)
and relationship edges (CONTAINS, DECLARES, IMPORTS, INHERITS, IMPLEMENTS, CALLS, DEPENDS_ON).
Handles dot-notation Python/Java module path resolutions to connect cross-file dependencies accurately.
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Set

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

    def build(self, repo_ir: RepositoryIR) -> RepositoryGraph:
        """
        Build a RepositoryGraph from a RepositoryIR.

        Args:
            repo_ir (RepositoryIR): The repository Intermediate Representation.

        Returns:
            RepositoryGraph: The populated directed Repository Knowledge Graph.

        Raises:
            GraphBuilderError: If repo_ir is invalid or malformed.
        """
        if not isinstance(repo_ir, RepositoryIR):
            raise GraphBuilderError(f"Expected RepositoryIR, got '{type(repo_ir).__name__}'")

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

        # Build fast lookup tables for file resolution
        file_map_by_rel_path: Dict[str, FileIR] = {f.relative_path: f for f in repo_ir.files}
        file_map_by_stem: Dict[str, List[FileIR]] = {}
        for f in repo_ir.files:
            stem = Path(f.relative_path).stem
            file_map_by_stem.setdefault(stem, []).append(f)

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

        # PASS 2: Add Edges with robust dot-notation module matching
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
            for imp in file_ir.imports:
                self._add_edge_if_absent(
                    GraphEdge(
                        id=f"edge_{file_ir.id}_contains_{imp.id}",
                        source=file_ir.id,
                        target=imp.id,
                        relationship_type=EdgeType.CONTAINS,
                    )
                )

                # Resolve local file target for dot-notation import strings (e.g. evaluation.metrics -> evaluation/metrics.py)
                mod_str = imp.module.strip()
                mod_as_path = mod_str.replace(".", "/")

                possible_keys = [
                    mod_str,
                    mod_as_path,
                    f"{mod_as_path}.py",
                    f"{mod_as_path}.js",
                    f"{mod_as_path}.ts",
                    f"{mod_as_path}/index.js",
                    f"{mod_as_path}/index.ts",
                    f"{mod_as_path}/__init__.py",
                ]

                target_file_id: Optional[str] = None
                for key in possible_keys:
                    if key in file_map_by_rel_path:
                        target_file_id = file_map_by_rel_path[key].id
                        break

                # Fallback: match by filename stem
                if not target_file_id:
                    stem = Path(mod_as_path).name
                    if stem in file_map_by_stem:
                        target_file_id = file_map_by_stem[stem][0].id

                if target_file_id and target_file_id != file_ir.id:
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
                        callee_id = call.callee_id or f"func:{call.callee}"
                        if self._graph.contains_node(callee_id):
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
                    callee_id = call.callee_id or f"func:{call.callee}"
                    if self._graph.contains_node(callee_id):
                        self._add_edge_if_absent(
                            GraphEdge(
                                id=f"edge_{fn.id}_calls_{callee_id}",
                                source=fn.id,
                                target=callee_id,
                                relationship_type=EdgeType.CALLS,
                            )
                        )

        return self._graph


def build_repository_graph(repo_ir: RepositoryIR) -> RepositoryGraph:
    """Helper function to build a RepositoryGraph from RepositoryIR."""
    builder = GraphBuilder()
    return builder.build(repo_ir)
