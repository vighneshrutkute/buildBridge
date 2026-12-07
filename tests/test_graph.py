"""tests/test_graph.py – Tests for Dijkstra graph routing (using own MinHeap, no stdlib shortcuts)."""
import ast
import inspect
import unittest
from dsa import graph as graph_mod
from dsa.graph import build_corridor_graph, dijkstra_shortest_path


class TestGraphDijkstra(unittest.TestCase):

    def setUp(self):
        self.sites = [
            {"id": 1, "name": "Site R", "city": "Hyderabad", "latitude": 17.4435, "longitude": 78.3772},
            {"id": 2, "name": "Site D", "city": "Hyderabad", "latitude": 17.4485, "longitude": 78.3945},
            {"id": 3, "name": "Mumbai BKC Site", "city": "Mumbai", "latitude": 19.0657, "longitude": 72.8687},
            {"id": 4, "name": "Delhi NCR Logistics Yard", "city": "Delhi NCR", "latitude": 28.6280, "longitude": 77.3649},
        ]

    def test_no_builtin_sort_or_heapq(self):
        src = inspect.getsource(graph_mod)
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse(any(a.name == "heapq" for a in node.names))
            elif isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "heapq")
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    self.assertNotEqual(node.func.id, "sorted")
                elif isinstance(node.func, ast.Attribute):
                    self.assertNotEqual(node.func.attr, "sort")

    def test_shortest_path_local(self):
        nodes, adj = build_corridor_graph(self.sites)
        res = dijkstra_shortest_path(nodes, adj, "site_2", "site_1")
        self.assertIsNotNone(res)
        self.assertEqual(res["src"]["name"], "Site D")
        self.assertEqual(res["dest"]["name"], "Site R")
        self.assertTrue(len(res["path_coords"]) >= 2)
        self.assertTrue(len(res["hop_segments"]) >= 1)
        self.assertTrue(len(res["explored_edges"]) >= 1)
        self.assertTrue(len(res["trace_steps"]) >= 2)
        self.assertGreater(res["total_distance_km"], 0)

    def test_shortest_path_cross_india(self):
        nodes, adj = build_corridor_graph(self.sites)
        res = dijkstra_shortest_path(nodes, adj, "site_3", "site_4")
        self.assertIsNotNone(res)
        self.assertEqual(res["src"]["name"], "Mumbai BKC Site")
        self.assertEqual(res["dest"]["name"], "Delhi NCR Logistics Yard")
        self.assertTrue(len(res["hop_segments"]) >= 4)
        self.assertGreater(res["total_distance_km"], 1000)


if __name__ == "__main__":
    unittest.main()
