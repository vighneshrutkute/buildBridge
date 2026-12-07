# __init__.py – expose DSA utilities
"""DSA package exposing core algorithms.
All functions are pure Python and avoid built‑in shortcuts per the spec.
"""
from .filtering import filter_listings
from .sorting import merge_sort
from .searching import binary_search_best_fit
from .heap import MinHeap
from .geo import haversine
from .matching import find_best_plans
from .graph import build_corridor_graph, dijkstra_shortest_path
