"""
graph_queries.py

Provides high-level search and traversal query APIs over a RepositoryGraph.

Includes methods for locating specific nodes (classes, functions, methods, files, packages),
tracing dependencies/dependents, finding callers/callees, navigating parent/child hierarchies,
and keyword searching.
"""

from typing import List, Optional, Set

from graph.edge import EdgeType
from graph.graph import RepositoryGraph
from graph.node import GraphNode, NodeType


def find_class(graph: RepositoryGraph, query: str) -> List[GraphNode]:
    """Find Class nodes matching name or qualified_name."""
    classes = graph.find_nodes_by_type(NodeType.CLASS)
    q_lower = query.lower()
    return [c for c in classes if q_lower in c.name.lower() or q_lower in c.qualified_name.lower()]


def find_function(graph: RepositoryGraph, query: str) -> List[GraphNode]:
    """Find Function nodes matching name or qualified_name."""
    funcs = graph.find_nodes_by_type(NodeType.FUNCTION)
    q_lower = query.lower()
    return [f for f in funcs if q_lower in f.name.lower() or q_lower in f.qualified_name.lower()]


def find_method(graph: RepositoryGraph, query: str) -> List[GraphNode]:
    """Find Method nodes matching name or qualified_name."""
    methods = graph.find_nodes_by_type(NodeType.METHOD)
    q_lower = query.lower()
    return [m for m in methods if q_lower in m.name.lower() or q_lower in m.qualified_name.lower()]


def find_file(graph: RepositoryGraph, query: str) -> List[GraphNode]:
    """Find File nodes matching file name or relative_path."""
    files = graph.find_nodes_by_type(NodeType.FILE)
    q_lower = query.lower()
    return [f for f in files if q_lower in f.name.lower() or q_lower in f.relative_path.lower()]


def find_package(graph: RepositoryGraph, query: str) -> List[GraphNode]:
    """Find Package nodes matching package name."""
    packages = graph.find_nodes_by_type(NodeType.PACKAGE)
    q_lower = query.lower()
    return [p for p in packages if q_lower in p.name.lower() or q_lower in p.qualified_name.lower()]


def find_dependencies(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """Find all target nodes that node_id depends on (outgoing IMPORTS or DEPENDS_ON edges)."""
    if not graph.contains_node(node_id):
        return []
    dep_targets: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.source == node_id and edge.relationship_type in (EdgeType.IMPORTS, EdgeType.DEPENDS_ON):
            node = graph.find_node(edge.target)
            if node:
                dep_targets.append(node)
    return dep_targets


def find_dependents(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """Find all source nodes that depend on node_id (incoming IMPORTS or DEPENDS_ON edges)."""
    if not graph.contains_node(node_id):
        return []
    dep_sources: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.target == node_id and edge.relationship_type in (EdgeType.IMPORTS, EdgeType.DEPENDS_ON):
            node = graph.find_node(edge.source)
            if node:
                dep_sources.append(node)
    return dep_sources


def find_callers(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """Find all function/method nodes that call node_id (incoming CALLS edges)."""
    if not graph.contains_node(node_id):
        return []
    callers: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.target == node_id and edge.relationship_type == EdgeType.CALLS:
            node = graph.find_node(edge.source)
            if node:
                callers.append(node)
    return callers


def find_callees(graph: RepositoryGraph, node_id: str) -> List[GraphNode]:
    """Find all function/method nodes that node_id calls (outgoing CALLS edges)."""
    if not graph.contains_node(node_id):
        return []
    callees: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.source == node_id and edge.relationship_type == EdgeType.CALLS:
            node = graph.find_node(edge.target)
            if node:
                callees.append(node)
    return callees


def find_children(graph: RepositoryGraph, parent_id: str) -> List[GraphNode]:
    """Find all child nodes contained within parent_id (outgoing CONTAINS or DECLARES edges)."""
    if not graph.contains_node(parent_id):
        return []
    children: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.source == parent_id and edge.relationship_type in (EdgeType.CONTAINS, EdgeType.DECLARES):
            node = graph.find_node(edge.target)
            if node:
                children.append(node)
    return children


def find_parents(graph: RepositoryGraph, child_id: str) -> List[GraphNode]:
    """Find all parent nodes containing child_id (incoming CONTAINS or DECLARES edges)."""
    if not graph.contains_node(child_id):
        return []
    parents: List[GraphNode] = []
    for edge in graph.all_edges():
        if edge.target == child_id and edge.relationship_type in (EdgeType.CONTAINS, EdgeType.DECLARES):
            node = graph.find_node(edge.source)
            if node:
                parents.append(node)
    return parents


def search(graph: RepositoryGraph, query: str) -> List[GraphNode]:
    """Search for nodes matching query across name, qualified_name, or relative_path."""
    q_lower = query.lower()
    matches: List[GraphNode] = []
    for node in graph.all_nodes():
        if (
            q_lower in node.name.lower()
            or q_lower in node.qualified_name.lower()
            or q_lower in node.relative_path.lower()
        ):
            matches.append(node)
    return matches
