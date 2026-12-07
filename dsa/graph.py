"""graph.py – Weighted road-corridor graph & Dijkstra shortest-path routing.

Strict DSA rules:
  - Uses our own MinHeap (dsa/heap.py), merge_sort (dsa/sorting.py), and haversine (dsa/geo.py).
  - Pure-Python implementation without stdlib sort/priority-queue helpers.
"""
from .geo import haversine
from .heap import MinHeap
from .sorting import merge_sort


# Transit corridor hub junctions across India + Hyderabad intra-city intersections
# so Dijkstra produces realistic multi-hop highway and local road paths.
CORRIDOR_HUBS = [
    # Hyderabad local arterial hubs
    {"id": "hub_hitec", "name": "Cyber Towers Junction", "city": "Hyderabad", "lat": 17.4504, "lon": 78.3808},
    {"id": "hub_madhapur", "name": "Madhapur Kavuri Junction", "city": "Hyderabad", "lat": 17.4418, "lon": 78.3910},
    {"id": "hub_gachibowli", "name": "ORR Gachibowli Clover", "city": "Hyderabad", "lat": 17.4430, "lon": 78.3525},
    {"id": "hub_kondapur", "name": "Kondapur Miyapur Link", "city": "Hyderabad", "lat": 17.4765, "lon": 78.3680},
    {"id": "hub_kukatpally", "name": "NH-65 Kukatpally Hub", "city": "Hyderabad", "lat": 17.4849, "lon": 78.4138},
    {"id": "hub_hyd_orr", "name": "Hyderabad NH-44 Interchange", "city": "Hyderabad", "lat": 17.3650, "lon": 78.4800},
    # National freight highway hubs
    {"id": "hub_pune", "name": "Pune NH-48 Expressway Hub", "city": "Pune", "lat": 18.5204, "lon": 73.8567},
    {"id": "hub_nashik", "name": "Nashik NH-60 Freight Node", "city": "Nashik", "lat": 19.9975, "lon": 73.7898},
    {"id": "hub_surat", "name": "Surat NH-48 Freight Hub", "city": "Surat", "lat": 21.1702, "lon": 72.8311},
    {"id": "hub_vadodara", "name": "Vadodara NH-48 Interchange", "city": "Vadodara", "lat": 22.3072, "lon": 73.1812},
    {"id": "hub_udaipur", "name": "Udaipur NH-48 Link", "city": "Udaipur", "lat": 24.5854, "lon": 73.7125},
    {"id": "hub_ajmer", "name": "Ajmer NH-8 Junction", "city": "Ajmer", "lat": 26.4499, "lon": 74.6399},
    {"id": "hub_kota", "name": "Kota NH-52 Corridor", "city": "Kota", "lat": 25.2138, "lon": 75.8648},
    {"id": "hub_agra", "name": "Agra Yamuna Expressway Hub", "city": "Agra", "lat": 27.1767, "lon": 78.0081},
    {"id": "hub_kanpur", "name": "Kanpur NH-19 Logistics Node", "city": "Kanpur", "lat": 26.4499, "lon": 80.3319},
    {"id": "hub_prayagraj", "name": "Prayagraj NH-19 Hub", "city": "Prayagraj", "lat": 25.4358, "lon": 81.8463},
    {"id": "hub_varanasi", "name": "Varanasi Eastern Freight Hub", "city": "Varanasi", "lat": 25.3176, "lon": 82.9739},
    {"id": "hub_dhanbad", "name": "Dhanbad GT Road Node", "city": "Dhanbad", "lat": 23.7957, "lon": 86.4304},
    {"id": "hub_bhopal", "name": "Bhopal Central Ring Hub", "city": "Bhopal", "lat": 23.2599, "lon": 77.4126},
    {"id": "hub_jhansi", "name": "Jhansi North-South Corridor", "city": "Jhansi", "lat": 25.4484, "lon": 78.5685},
    {"id": "hub_nagpur", "name": "Nagpur Zero-Mile Freight Hub", "city": "Nagpur", "lat": 21.1458, "lon": 79.0882},
    {"id": "hub_raipur", "name": "Raipur NH-53 Hub", "city": "Raipur", "lat": 21.2514, "lon": 81.6296},
    {"id": "hub_solapur", "name": "Solapur NH-65 Node", "city": "Solapur", "lat": 17.6599, "lon": 75.9064},
    {"id": "hub_kurnool", "name": "Kurnool NH-44 Corridor", "city": "Kurnool", "lat": 15.8281, "lon": 78.0373},
    {"id": "hub_vijayawada", "name": "Vijayawada NH-16 Junction", "city": "Vijayawada", "lat": 16.5062, "lon": 80.6480},
    {"id": "hub_visakhapatnam", "name": "Visakhapatnam NH-16 Coastal Hub", "city": "Visakhapatnam", "lat": 17.6868, "lon": 83.2185},
    {"id": "hub_vellore", "name": "Vellore NH-48 Interchange", "city": "Vellore", "lat": 12.9165, "lon": 79.1325},
    {"id": "hub_salem", "name": "Salem NH-544 Hub", "city": "Salem", "lat": 11.6643, "lon": 78.1460},
    {"id": "hub_coimbatore", "name": "Coimbatore NH-544 Node", "city": "Coimbatore", "lat": 11.0168, "lon": 76.9558},
]

# Undirected backbone highway links between corridor hubs
CORRIDOR_LINKS = [
    # Hyderabad local network
    ("hub_hitec", "hub_madhapur"),
    ("hub_hitec", "hub_gachibowli"),
    ("hub_hitec", "hub_kondapur"),
    ("hub_madhapur", "hub_gachibowli"),
    ("hub_madhapur", "hub_hyd_orr"),
    ("hub_kondapur", "hub_kukatpally"),
    ("hub_kukatpally", "hub_hitec"),
    ("hub_kukatpally", "hub_hyd_orr"),
    # South / Deccan links
    ("hub_hyd_orr", "hub_solapur"),
    ("hub_hyd_orr", "hub_kurnool"),
    ("hub_hyd_orr", "hub_vijayawada"),
    ("hub_hyd_orr", "hub_nagpur"),
    ("hub_solapur", "hub_pune"),
    ("hub_kurnool", "hub_vellore"),
    ("hub_vellore", "hub_salem"),
    ("hub_salem", "hub_coimbatore"),
    ("hub_vijayawada", "hub_visakhapatnam"),
    ("hub_vijayawada", "hub_vellore"),
    # West / Central links
    ("hub_pune", "hub_nashik"),
    ("hub_nashik", "hub_surat"),
    ("hub_nashik", "hub_nagpur"),
    ("hub_surat", "hub_vadodara"),
    ("hub_vadodara", "hub_udaipur"),
    ("hub_udaipur", "hub_ajmer"),
    ("hub_udaipur", "hub_kota"),
    ("hub_ajmer", "hub_agra"),
    ("hub_kota", "hub_bhopal"),
    ("hub_bhopal", "hub_jhansi"),
    ("hub_bhopal", "hub_nagpur"),
    ("hub_jhansi", "hub_agra"),
    ("hub_jhansi", "hub_kanpur"),
    # North / East links
    ("hub_agra", "hub_kanpur"),
    ("hub_kanpur", "hub_prayagraj"),
    ("hub_prayagraj", "hub_varanasi"),
    ("hub_varanasi", "hub_dhanbad"),
    ("hub_nagpur", "hub_raipur"),
    ("hub_raipur", "hub_visakhapatnam"),
    ("hub_raipur", "hub_dhanbad"),
]


def _add_edge(adj, u, v, weight):
    """Add an undirected weighted edge between u and v if not already present."""
    if u == v:
        return
    if u not in adj:
        adj[u] = []
    if v not in adj:
        adj[v] = []
    if not any(nbr == v for nbr, _ in adj[u]):
        adj[u].append((v, weight))
    if not any(nbr == u for nbr, _ in adj[v]):
        adj[v].append((u, weight))


def build_corridor_graph(sites, extra_nodes=None):
    """Build weighted undirected graph of sites + transit corridor junctions.

    Every site attaches to its 3 closest neighbors/hubs (using merge_sort + haversine)
    so any source and destination form a connected multi-hop route.
    """
    nodes = {}
    adj = {}

    for hub in CORRIDOR_HUBS:
        nid = hub["id"]
        nodes[nid] = {
            "id": nid,
            "name": hub["name"],
            "city": hub["city"],
            "lat": float(hub["lat"]),
            "lon": float(hub["lon"]),
            "kind": "hub",
        }
        adj[nid] = []

    for u, v in CORRIDOR_LINKS:
        if u in nodes and v in nodes:
            w = round(haversine(nodes[u]["lat"], nodes[u]["lon"], nodes[v]["lat"], nodes[v]["lon"]), 2)
            _add_edge(adj, u, v, w)

    # Add construction yards/sites and custom endpoints
    site_items = list(sites or []) + list(extra_nodes or [])
    for s in site_items:
        nid = str(s.get("node_id") or f"site_{s['id']}")
        nodes[nid] = {
            "id": nid,
            "name": s["name"],
            "city": s.get("city", ""),
            "lat": float(s["latitude"] if "latitude" in s else s["lat"]),
            "lon": float(s["longitude"] if "longitude" in s else s["lon"]),
            "kind": s.get("kind", "site"),
        }
        adj[nid] = []

    # Connect every site/custom node to its 3 closest corridor hubs (plus closest nearby site)
    all_hubs = [nodes[h["id"]] for h in CORRIDOR_HUBS]
    for nid, node in list(nodes.items()):
        if node["kind"] == "hub":
            continue
        scored_hubs = []
        for h in all_hubs:
            d = round(haversine(node["lat"], node["lon"], h["lat"], h["lon"]), 2)
            scored_hubs.append((d, h["id"]))
        sorted_hubs = merge_sort(scored_hubs, key=lambda x: x[0], reverse=False)
        for d, hid in sorted_hubs[:3]:
            _add_edge(adj, nid, hid, d)

    return nodes, adj


def dijkstra_shortest_path(nodes, adj, src_id, dest_id):
    """Run Dijkstra shortest path from src_id to dest_id using our own MinHeap."""
    if src_id not in nodes or dest_id not in nodes:
        return None

    dist = {nid: float("inf") for nid in nodes}
    prev = {nid: None for nid in nodes}
    visited = set()

    dist[src_id] = 0.0
    pq = MinHeap()
    pq.push((0.0, src_id))

    explored_edges = []
    explored_seen = set()
    trace_steps = []
    step_num = 0

    while len(pq) > 0:
        cur_dist, u = pq.pop()
        if u in visited:
            continue
        visited.add(u)
        step_num += 1

        relaxed_notes = []
        for v, w in adj.get(u, []):
            edge_key = (u, v) if u < v else (v, u)
            if edge_key not in explored_seen:
                explored_seen.add(edge_key)
                explored_edges.append({
                    "from_lat": nodes[u]["lat"],
                    "from_lon": nodes[u]["lon"],
                    "to_lat": nodes[v]["lat"],
                    "to_lon": nodes[v]["lon"],
                    "from_name": nodes[u]["name"],
                    "to_name": nodes[v]["name"],
                    "weight_km": w,
                })

            if v in visited:
                continue

            alt = round(cur_dist + w, 3)
            if alt < dist[v]:
                dist[v] = alt
                prev[v] = u
                pq.push((alt, v))
                relaxed_notes.append(f"{nodes[v]['name']} -> {round(alt, 2)} km")

        trace_steps.append({
            "step": step_num,
            "node_id": u,
            "node_name": nodes[u]["name"],
            "dist_km": round(cur_dist, 2),
            "relaxed": relaxed_notes[:4],
            "reached_dest": (u == dest_id),
        })

        if u == dest_id:
            break

    if dist[dest_id] == float("inf"):
        return None

    # Reconstruct path
    path_ids = []
    cur = dest_id
    while cur is not None:
        path_ids.append(cur)
        cur = prev[cur]
    path_ids.reverse()

    path_coords = [nodes[nid] for nid in path_ids]
    hop_segments = []
    for i in range(len(path_coords) - 1):
        a = path_coords[i]
        b = path_coords[i + 1]
        hop_km = round(haversine(a["lat"], a["lon"], b["lat"], b["lon"]), 2)
        hop_segments.append({
            "from_name": a["name"],
            "to_name": b["name"],
            "from_lat": a["lat"],
            "from_lon": a["lon"],
            "to_lat": b["lat"],
            "to_lon": b["lon"],
            "distance_km": hop_km,
        })

    return {
        "src": nodes[src_id],
        "dest": nodes[dest_id],
        "path_ids": path_ids,
        "path_coords": path_coords,
        "hop_segments": hop_segments,
        "total_distance_km": round(dist[dest_id], 2),
        "explored_edges": explored_edges,
        "trace_steps": trace_steps,
        "visited_count": len(visited),
        "node_count": len(nodes),
    }
