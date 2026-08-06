import unittest
import tempfile
from pathlib import Path

from graph import Graph, build_repository_graph


class TestGraph(unittest.TestCase):

    def test_graph_operations(self):
        g = Graph()
        g.add_node("A")
        g.add_node("B")
        g.add_edge("A", "B")
        g.add_edge("B", "C")

        self.assertIn("A", g.nodes())
        self.assertIn("B", g.nodes())
        self.assertIn("C", g.nodes())
        self.assertEqual(g.neighbors("A"), ["B"])
        self.assertEqual(g.neighbors("B"), ["C"])
        self.assertIn(("A", "B"), g.edges())
        self.assertIn(("B", "C"), g.edges())

        d = g.to_dict()
        self.assertIn("nodes", d)
        self.assertIn("edges", d)
        self.assertEqual(len(d["edges"]), 2)

    def test_build_repository_graph(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            (repo / "main.py").write_text("import helper\n", encoding="utf-8")
            (repo / "helper.py").write_text("class Helper:\n    pass\n", encoding="utf-8")

            g = build_repository_graph(str(repo))
            self.assertIn("main.py", g.nodes())
            self.assertIn("helper.py", g.nodes())
            self.assertEqual(g.neighbors("main.py"), ["helper.py"])


if __name__ == "__main__":
    unittest.main()
