"""
graph.py

Simple directed graph implementation
for repository relationships and dependencies.
"""

from analyzers.dependency_resolver import resolve_dependencies


class Graph:
    """
    Directed Graph representing file/module dependencies.
    """

    def __init__(self):
        # adjacency list
        self.graph = {}

    def add_node(self, node: str):
        if node not in self.graph:
            self.graph[node] = []

    def add_edge(self, source: str, destination: str):
        self.add_node(source)
        self.add_node(destination)

        if destination not in self.graph[source]:
            self.graph[source].append(destination)

    def neighbors(self, node: str):
        return self.graph.get(node, [])

    def nodes(self):
        return list(self.graph.keys())

    def edges(self):
        result = []
        for source in self.graph:
            for destination in self.graph[source]:
                result.append((source, destination))
        return result

    def display(self):
        for node, neighbors in self.graph.items():
            print(f"{node} -> {neighbors}")

    def to_dict(self) -> dict:
        """
        Convert graph into a dictionary representation for JSON serialization.
        """
        return {
            "nodes": self.nodes(),
            "edges": [{"source": src, "target": dst} for src, dst in self.edges()],
            "adjacency_list": self.graph
        }


def build_repository_graph(repo_path: str) -> Graph:
    """
    Build a Graph instance of repository local file dependencies.

    Args:
        repo_path (str): Repository path.

    Returns:
        Graph: Directed graph of repository local dependencies.
    """
    resolved_deps = resolve_dependencies(repo_path)
    g = Graph()

    for file_name, dep_data in resolved_deps.items():
        g.add_node(file_name)
        for local_dep in dep_data.get("local_dependencies", []):
            g.add_edge(file_name, local_dep)

    return g
