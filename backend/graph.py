"""
graph.py

Legacy directed graph wrapper retained for backward compatibility.
For the full Repository Knowledge Graph, use the `graph/` package.
"""

from services.analysis_service import get_cached_analysis, run_repository_analysis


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
    Build a legacy Graph instance of repository local file dependencies.

    Args:
        repo_path (str): Repository path or cached repository ID.

    Returns:
        Graph: Directed graph of repository local dependencies.
    """
    result = get_cached_analysis(repo_path) or run_repository_analysis(repo_path)
    dep_analysis = result.dependency_analysis or {}
    g = Graph()

    for summary in dep_analysis.get("file_summaries", []):
        file_name = summary.get("relative_path", "")
        if not file_name:
            continue
        g.add_node(file_name)
        for local_dep in summary.get("local_file_dependencies", []):
            g.add_edge(file_name, local_dep)

    return g
