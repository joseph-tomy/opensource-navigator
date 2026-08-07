"""
repository_graph.py

Unified facade module for the Repository Knowledge Graph system.

Exposes the central RepositoryGraph class along with builders, query helpers,
statistics calculators, serializers, and entity dataclasses.
"""

from graph.edge import DEFAULT_EDGE_WEIGHTS, EdgeType, GraphEdge
from graph.graph import RepositoryGraph, RepositoryGraphError
from graph.graph_builder import GraphBuilder, GraphBuilderError, build_repository_graph
from graph.graph_queries import (
    find_callees,
    find_callers,
    find_children,
    find_class,
    find_dependencies,
    find_dependents,
    find_file,
    find_function,
    find_method,
    find_package,
    find_parents,
    search,
)
from graph.graph_serializer import (
    graph_from_dict,
    graph_to_dict,
    graph_to_json,
)
from graph.graph_statistics import GraphStatistics, calculate_graph_statistics
from graph.node import GraphNode, NodeType

__all__ = [
    "RepositoryGraph",
    "RepositoryGraphError",
    "GraphNode",
    "NodeType",
    "GraphEdge",
    "EdgeType",
    "DEFAULT_EDGE_WEIGHTS",
    "GraphBuilder",
    "GraphBuilderError",
    "build_repository_graph",
    "GraphStatistics",
    "calculate_graph_statistics",
    "graph_to_dict",
    "graph_to_json",
    "graph_from_dict",
    "find_class",
    "find_function",
    "find_method",
    "find_file",
    "find_package",
    "find_dependencies",
    "find_dependents",
    "find_callers",
    "find_callees",
    "find_children",
    "find_parents",
    "search",
]
