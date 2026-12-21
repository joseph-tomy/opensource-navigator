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
        self._outgoing: Dict[str, List[GraphEdge]] = {}
        self._incoming: Dict[str, List[GraphEdge]] = {}
        self._nodes_by_rel_path: Dict[str, List[GraphNode]] = {}
        self._nodes_by_name: Dict[str, List[GraphNode]] = {}

        if HAS_NETWORKX:
            self._nx_graph = nx.MultiDiGraph()
        else:
            self._nx_graph = None

    @staticmethod
    def _norm_rel_path(relative_path: str) -> str:
        return (relative_path or "").replace("\\", "/").strip().lstrip("/")

    def _index_node(self, node: GraphNode) -> None:
        norm_rel = self._norm_rel_path(node.relative_path)
        if norm_rel:
            self._nodes_by_rel_path.setdefault(norm_rel, []).append(node)
        if node.name:
            self._nodes_by_name.setdefault(node.name, []).append(node)

    def _unindex_node(self, node: GraphNode) -> None:
        norm_rel = self._norm_rel_path(node.relative_path)
        if norm_rel in self._nodes_by_rel_path:
            remaining = [n for n in self._nodes_by_rel_path[norm_rel] if n.id != node.id]
            if remaining:
                self._nodes_by_rel_path[norm_rel] = remaining
            else:
                del self._nodes_by_rel_path[norm_rel]
        if node.name in self._nodes_by_name:
            remaining = [n for n in self._nodes_by_name[node.name] if n.id != node.id]
            if remaining:
                self._nodes_by_name[node.name] = remaining
            else:
                del self._nodes_by_name[node.name]

    def add_node(self, node: GraphNode) -> None:
        """
        Add a node to the graph.

        Args:
            node (GraphNode): Node instance to add.
        """
        if not isinstance(node, GraphNode):
            raise RepositoryGraphError(f"Expected GraphNode instance, got '{type(node).__name__}'")

        if node.id in self._nodes:
            self._unindex_node(self._nodes[node.id])

        self._nodes[node.id] = node
        self._index_node(node)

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

        # Remove connected edges using adjacency indexes
        connected_edge_ids = {
            e.id for e in self._outgoing.get(node_id, [])
        } | {
            e.id for e in self._incoming.get(node_id, [])
        }
        for edge_id in connected_edge_ids:
            self.remove_edge(edge_id)

        node = self._nodes.pop(node_id)
        self._unindex_node(node)
        self._outgoing.pop(node_id, None)
        self._incoming.pop(node_id, None)

        if HAS_NETWORKX and self._nx_graph.has_node(node_id):
            self._nx_graph.remove_node(node_id)

    def add_edge(self, edge: GraphEdge) -> None:
        """
        Add a directed edge to the graph.

        Args:
            edge (GraphEdge): Edge instance to add.
        """
        if not isinstance(edge, GraphEdge):
            raise RepositoryGraphError(f"Expected GraphEdge instance, got '{type(edge).__name__}'")

        if edge.source not in self._nodes or edge.target not in self._nodes:
            raise RepositoryGraphError(
                f"Cannot add edge '{edge.id}': Source '{edge.source}' or target '{edge.target}' node does not exist in graph."
            )

        if edge.id in self._edges:
            self.remove_edge(edge.id)

        self._edges[edge.id] = edge
        key = (edge.source, edge.target)
        if key not in self._edge_lookup:
            self._edge_lookup[key] = []
        if edge.id not in self._edge_lookup[key]:
            self._edge_lookup[key].append(edge.id)

        self._outgoing.setdefault(edge.source, []).append(edge)
        self._incoming.setdefault(edge.target, []).append(edge)

        if HAS_NETWORKX:
            rel_val = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
            cost_val = 1.0 / max(edge.weight, 0.01)
            self._nx_graph.add_edge(
                edge.source,
                edge.target,
                key=edge.id,
                weight=edge.weight,
                cost=cost_val,
                relationship=rel_val,
            )

    def remove_edge(self, edge_id: str) -> None:
        """
        Remove an edge from the graph by its ID.

        Args:
            edge_id (str): Unique identifier of the edge to remove.
        """
        if edge_id not in self._edges:
            return

        edge = self._edges.pop(edge_id)

        if edge.source in self._outgoing:
            remaining = [e for e in self._outgoing[edge.source] if e.id != edge_id]
            if remaining:
                self._outgoing[edge.source] = remaining
            else:
                del self._outgoing[edge.source]

        if edge.target in self._incoming:
            remaining = [e for e in self._incoming[edge.target] if e.id != edge_id]
            if remaining:
                self._incoming[edge.target] = remaining
            else:
                del self._incoming[edge.target]

        key = (edge.source, edge.target)
        if key in self._edge_lookup and edge_id in self._edge_lookup[key]:
            self._edge_lookup[key].remove(edge_id)
            if not self._edge_lookup[key]:
                del self._edge_lookup[key]

        if HAS_NETWORKX and self._nx_graph.has_edge(edge.source, edge.target, key=edge_id):
            self._nx_graph.remove_edge(edge.source, edge.target, key=edge_id)

    def find_node(self, node_id: str) -> Optional[GraphNode]:
        """Find a node by its unique ID."""
        return self._nodes.get(node_id)

    def find_nodes_by_path(self, relative_path: str) -> List[GraphNode]:
        """Find all nodes matching a normalized relative path in O(1) lookup time."""
        norm_rel = self._norm_rel_path(relative_path)
        return list(self._nodes_by_rel_path.get(norm_rel, []))

    def find_nodes_by_name(self, name: str) -> List[GraphNode]:
        """Find all nodes matching an exact name in O(1) lookup time."""
        return list(self._nodes_by_name.get(name, []))

    def outgoing_edges(self, node_id: str) -> List[GraphEdge]:
        """Return all outgoing GraphEdge instances for node_id in O(degree) time."""
        return list(self._outgoing.get(node_id, []))

    def incoming_edges(self, node_id: str) -> List[GraphEdge]:
        """Return all incoming GraphEdge instances for node_id in O(degree) time."""
        return list(self._incoming.get(node_id, []))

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
        """Get all neighbor nodes (both incoming and outgoing) in O(degree) time."""
        if node_id not in self._nodes:
            return []
        neighbor_ids: Set[str] = {
            edge.target for edge in self._outgoing.get(node_id, [])
        }
        neighbor_ids.update(
            edge.source for edge in self._incoming.get(node_id, [])
        )
        return [self._nodes[nid] for nid in neighbor_ids if nid in self._nodes]

    def outgoing(self, node_id: str) -> List[GraphNode]:
        """Get all target nodes connected by outgoing edges from node_id in O(degree) time."""
        if node_id not in self._nodes:
            return []
        target_ids = {edge.target for edge in self._outgoing.get(node_id, [])}
        return [self._nodes[tid] for tid in target_ids if tid in self._nodes]

    def incoming(self, node_id: str) -> List[GraphNode]:
        """Get all source nodes connected by incoming edges to node_id in O(degree) time."""
        if node_id not in self._nodes:
            return []
        source_ids = {edge.source for edge in self._incoming.get(node_id, [])}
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
