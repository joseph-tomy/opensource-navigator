"""
graph_serializer.py

Provides JSON serialization and deserialization utilities for a RepositoryGraph.

Exports graph data into standard JSON, React Flow, or Cytoscape formats for seamless
frontend dashboard integration.
"""

import json
from typing import Any, Dict, Optional

from graph.edge import EdgeType, GraphEdge
from graph.graph import RepositoryGraph
from graph.node import GraphNode, NodeType
from graph.graph_statistics import GraphStatistics, calculate_graph_statistics


def graph_to_dict(
    graph: RepositoryGraph,
    format_type: str = "standard",
    stats: Optional[GraphStatistics] = None,
) -> Dict[str, Any]:
    """
    Export RepositoryGraph into a dictionary representation.

    Args:
        graph (RepositoryGraph): The graph instance to serialize.
        format_type (str): Format specification ("standard", "react_flow", or "cytoscape").
        stats (Optional[GraphStatistics]): Precomputed graph statistics to reuse.

    Returns:
        Dict[str, Any]: Dictionary payload ready for JSON dumping or API responses.
    """
    if format_type == "react_flow":
        rf_nodes = []
        for node in graph.all_nodes():
            rf_nodes.append({
                "id": node.id,
                "type": node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type),
                "data": {
                    "label": node.name,
                    "qualified_name": node.qualified_name,
                    "node_type": node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type),
                    "language": node.language,
                    "relative_path": node.relative_path,
                    "line_number": node.line_number,
                },
                "position": {"x": 0, "y": 0},
            })

        rf_edges = []
        for edge in graph.all_edges():
            rel_str = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
            rf_edges.append({
                "id": edge.id,
                "source": edge.source,
                "target": edge.target,
                "label": rel_str,
                "weight": edge.weight,
                "animated": rel_str in ("CALLS", "IMPORTS"),
            })

        return {"nodes": rf_nodes, "edges": rf_edges}

    elif format_type == "cytoscape":
        cy_nodes = []
        for node in graph.all_nodes():
            cy_nodes.append({
                "data": {
                    "id": node.id,
                    "name": node.name,
                    "qualified_name": node.qualified_name,
                    "node_type": node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type),
                    "language": node.language,
                    "relative_path": node.relative_path,
                }
            })

        cy_edges = []
        for edge in graph.all_edges():
            rel_str = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
            cy_edges.append({
                "data": {
                    "id": edge.id,
                    "source": edge.source,
                    "target": edge.target,
                    "label": rel_str,
                    "weight": edge.weight,
                }
            })

        return {"elements": {"nodes": cy_nodes, "edges": cy_edges}}

    else:  # Standard format
        resolved_stats = stats if stats is not None else calculate_graph_statistics(graph)
        return {
            "nodes": [node.to_dict() for node in graph.all_nodes()],
            "edges": [edge.to_dict() for edge in graph.all_edges()],
            "statistics": resolved_stats.to_dict(),
        }


def graph_to_json(graph: RepositoryGraph, indent: int = 2, format_type: str = "standard") -> str:
    """
    Serialize RepositoryGraph into a formatted JSON string.

    Args:
        graph (RepositoryGraph): The graph instance to serialize.
        indent (int): JSON indentation level.
        format_type (str): Serialization format ("standard", "react_flow", or "cytoscape").

    Returns:
        str: Validated JSON payload.
    """
    dict_repr = graph_to_dict(graph, format_type=format_type)
    return json.dumps(dict_repr, indent=indent, ensure_ascii=False)


def graph_from_dict(data: Dict[str, Any]) -> RepositoryGraph:
    """
    Reconstruct a RepositoryGraph from a standard dictionary payload.

    Args:
        data (Dict[str, Any]): Dictionary containing 'nodes' and 'edges'.

    Returns:
        RepositoryGraph: Reconstructed graph instance.
    """
    graph = RepositoryGraph()

    for n_data in data.get("nodes", []):
        try:
            n_type = NodeType(n_data["node_type"])
        except ValueError:
            n_type = NodeType.FILE

        node = GraphNode(
            id=n_data["id"],
            name=n_data.get("name", ""),
            qualified_name=n_data.get("qualified_name", ""),
            node_type=n_type,
            language=n_data.get("language", "Unknown"),
            relative_path=n_data.get("relative_path", ""),
            line_number=n_data.get("line_number"),
            metadata=n_data.get("metadata", {}),
        )
        graph.add_node(node)

    for e_data in data.get("edges", []):
        try:
            r_type = EdgeType(e_data["relationship_type"])
        except ValueError:
            r_type = EdgeType.DEPENDS_ON

        edge = GraphEdge(
            id=e_data["id"],
            source=e_data["source"],
            target=e_data["target"],
            relationship_type=r_type,
            weight=e_data.get("weight", 1.0),
            metadata=e_data.get("metadata", {}),
        )
        graph.add_edge(edge)

    return graph
