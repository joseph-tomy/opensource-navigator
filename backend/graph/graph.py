"""
graph.py

Core implementation of the RepositoryGraph.

Wraps an internal directed graph engine (using NetworkX with pure Python fallback)
and exposes domain-specific methods for managing nodes (GraphNode) and edges (GraphEdge).
"""

from typing import Dict, List, Optional, Set, Union

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False

from graph.edge import EdgeType, GraphEdge
from graph.node import GraphNode, NodeType


class RepositoryGraphError(Exception):
    """Base exception for Repository Graph operations."""

    pass


class RepositoryGraph:
    """
    Central Repository Knowledge Graph class.

    Decouples graph storage from domain logic, exposing high-level operations for
    nodes and edges while hiding low-level directed graph data structures.
    """

    def __init__(self):
        self._nodes: Dict[str, GraphNode] = {}
        self._edges: Dict[str, GraphEdge] = {}
        self._edge_lookup: Dict[tuple[str, str], List[str]] = {}

        if HAS_NETWORKX:
            self._nx_graph = nx.DiGraph()
        else:
            self._nx_graph = None

    def add_node(self, node: GraphNode) -> None:
        """
        Add a node to the graph.

        Args:
            node (GraphNode): Node instance to add.
        """
        if not isinstance(node, GraphNode):
            raise RepositoryGraphError(f"Expected GraphNode instance, got '{type(node).__name__}'")

        self._nodes[node.id] = node

        if HAS_NETWORKX:
            self._nx_graph.add_node(node.id, node=node, type=node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type))

    def remove_node(self, node_id: str) -> None:
        """
        Remove a node and all connected edges from the graph.

        Args:
            node_id (str): Unique identifier of the node to remove.
        """
        if node_id not in self._nodes:
            return

        del self._nodes[node_id]

        # Remove connected edges
        edges_to_remove = [
            edge_id
            for edge_id, edge in self._edges.items()
            if edge.source == node_id or edge.target == node_id
        ]
        for edge_id in edges_to_remove:
            self.remove_edge(edge_id)

        if HAS_NETWORKX and self._nx_graph.has_node(node_id):
            self._nx_graph.remove_node(node_id)

    def add_edge(self, edge: GraphEdge) -> None:
        """
        Add a directed edge to the graph. Automatically adds source and target nodes if absent.

        Args:
            edge (GraphEdge): Edge instance to add.
        """
        if not isinstance(edge, GraphEdge):
            raise RepositoryGraphError(f"Expected GraphEdge instance, got '{type(edge).__name__}'")

        if edge.source not in self._nodes or edge.target not in self._nodes:
            raise RepositoryGraphError(
                f"Cannot add edge '{edge.id}': Source '{edge.source}' or target '{edge.target}' node does not exist in graph."
            )

        self._edges[edge.id] = edge
        key = (edge.source, edge.target)
        if key not in self._edge_lookup:
            self._edge_lookup[key] = []
        if edge.id not in self._edge_lookup[key]:
            self._edge_lookup[key].append(edge.id)

        if HAS_NETWORKX:
            rel_val = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
            self._nx_graph.add_edge(edge.source, edge.target, key=edge.id, weight=edge.weight, relationship=rel_val)

    def remove_edge(self, edge_id: str) -> None:
        """
        Remove an edge from the graph by its ID.

        Args:
            edge_id (str): Unique identifier of the edge to remove.
        """
        if edge_id not in self._edges:
            return

        edge = self._edges[edge_id]
        del self._edges[edge_id]

        key = (edge.source, edge.target)
        if key in self._edge_lookup and edge_id in self._edge_lookup[key]:
            self._edge_lookup[key].remove(edge_id)
            if not self._edge_lookup[key]:
                del self._edge_lookup[key]

        if HAS_NETWORKX and self._nx_graph.has_edge(edge.source, edge.target):
            # If no more edges remain between source and target, remove networkx edge
            if key not in self._edge_lookup:
                self._nx_graph.remove_edge(edge.source, edge.target)

    def find_node(self, node_id: str) -> Optional[GraphNode]:
        """Find a node by its unique ID."""
        return self._nodes.get(node_id)

    def find_nodes_by_type(self, node_type: Union[NodeType, str]) -> List[GraphNode]:
        """Find all nodes matching a specific NodeType."""
        target_type = node_type.value if hasattr(node_type, "value") else str(node_type)
        return [
            node
            for node in self._nodes.values()
            if (node.node_type.value if hasattr(node.node_type, "value") else str(node.node_type)) == target_type
        ]

    def find_nodes_by_language(self, language: str) -> List[GraphNode]:
        """Find all nodes matching a specific programming language."""
        lang_lower = language.lower()
        return [node for node in self._nodes.values() if node.language.lower() == lang_lower]

    def neighbors(self, node_id: str) -> List[GraphNode]:
        """Get all neighbor nodes (both incoming and outgoing)."""
        if node_id not in self._nodes:
            return []
        neighbor_ids: Set[str] = set()
        for edge in self._edges.values():
            if edge.source == node_id:
                neighbor_ids.add(edge.target)
            elif edge.target == node_id:
                neighbor_ids.add(edge.source)
        return [self._nodes[nid] for nid in neighbor_ids if nid in self._nodes]

    def outgoing(self, node_id: str) -> List[GraphNode]:
        """Get all target nodes connected by outgoing edges from node_id."""
        if node_id not in self._nodes:
            return []
        target_ids = {edge.target for edge in self._edges.values() if edge.source == node_id}
        return [self._nodes[tid] for tid in target_ids if tid in self._nodes]

    def incoming(self, node_id: str) -> List[GraphNode]:
        """Get all source nodes connected by incoming edges to node_id."""
        if node_id not in self._nodes:
            return []
        source_ids = {edge.source for edge in self._edges.values() if edge.target == node_id}
        return [self._nodes[sid] for sid in source_ids if sid in self._nodes]

    def contains_node(self, node_id: str) -> bool:
        """Check if a node ID exists in the graph."""
        return node_id in self._nodes

    def contains_edge(self, source_id: str, target_id: str) -> bool:
        """Check if any directed edge exists between source_id and target_id."""
        return (source_id, target_id) in self._edge_lookup and len(self._edge_lookup[(source_id, target_id)]) > 0

    def node_count(self) -> int:
        """Return total number of nodes in the graph."""
        return len(self._nodes)

    def edge_count(self) -> int:
        """Return total number of edges in the graph."""
        return len(self._edges)

    def all_nodes(self) -> List[GraphNode]:
        """Return all GraphNode instances."""
        return list(self._nodes.values())

    def all_edges(self) -> List[GraphEdge]:
        """Return all GraphEdge instances."""
        return list(self._edges.values())

    def subgraph(self, node_ids: List[str]) -> "RepositoryGraph":
        """
        Create an induced subgraph containing only the specified node_ids and their connecting edges.

        Args:
            node_ids (List[str]): List of node IDs to include in the subgraph.

        Returns:
            RepositoryGraph: A new RepositoryGraph instance representing the subgraph.
        """
        sub = RepositoryGraph()
        valid_ids = set(node_ids).intersection(self._nodes.keys())

        for nid in valid_ids:
            sub.add_node(self._nodes[nid])

        for edge in self._edges.values():
            if edge.source in valid_ids and edge.target in valid_ids:
                sub.add_edge(edge)

        return sub
