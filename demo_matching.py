"""demo_matching.py – CLI demonstration of the BuildBridge matching pipeline.

Demonstrates:
  1. The 1,000-bricks benchmark scenario (Site R requesting 1,000 bricks).
     Sites A (600 @ ~2.9km), B (300 @ ~5.0km), C (500 @ ~7.9km), D (400 @ ~1.9km).
     Outputs stage-by-stage pipeline execution, culminating in the optimal plan:
     Site D (400) + Site A (600) = 1000 units, leftover 0, ~5 km.
  2. The greedy-limitation counter-example:
     Need 600 units; listings: 400 @ 1 km, 300 @ 2 km, 300 @ 3 km.
     Compares nearest-first greedy (400 + 300 = 700, leftover 100) against
     the bounded exact search (300 + 300 = 600, leftover 0).
"""
import sys
from pathlib import Path
from db import get_standalone_db
from dsa.matching import find_best_plans

def get_db_scenario(conn):
    """Fetch benchmark requirement and candidate brick listings from the database."""
    cur = conn.cursor()

    # Find Site R
    cur.execute("SELECT id, latitude, longitude FROM Sites WHERE name = 'Site R'")
    row = cur.fetchone()
    if not row:
        raise RuntimeError("Site R not found. Please run: python seed.py --reset")
    site_r_id, lat_r, lon_r = row[0], row[1], row[2]

    # Find open Bricks requirement for Site R
    cur.execute("""
        SELECT material_name, preferred_condition, required_quantity
        FROM Requests
        WHERE site_id = ? AND material_name = 'Bricks'
    """, (site_r_id,))
    req_row = cur.fetchone()
    if not req_row:
        raise RuntimeError("Bricks requirement for Site R not found in database.")

    requirement = {
        "material_name": req_row[0],
        "condition": req_row[1],
        "quantity": req_row[2],
        "requester_lat": lat_r,
        "requester_lon": lon_r,
        "requester_site_id": site_r_id,
    }

    # Fetch all candidate brick listings with their site details
    cur.execute("""
        SELECT m.id, m.site_id, s.name as site_name, m.material_name, m.quantity,
               m.price_per_unit, m.condition, m.allow_partial, s.latitude, s.longitude
        FROM Materials m
        JOIN Sites s ON m.site_id = s.id
        WHERE m.material_name = 'Bricks' AND m.status = 'Active'
    """)
    listings = [dict(r) for r in cur.fetchall()]
    return requirement, listings

def run_counter_example():
    """Run the classic greedy heuristic limitation counter-example."""
    print("\n" + "=" * 65)
    print(" PART 2: GREEDY-LIMITATION COUNTER-EXAMPLE")
    print("=" * 65)
    print("Scenario:")
    print("  Requirement: 600 units (whole discrete batches, allow_partial=0)")
    print("  Available Listings:")
    print("    - Site 1: 400 units @ 1.0 km (nearest)")
    print("    - Site 2: 300 units @ 2.0 km")
    print("    - Site 3: 300 units @ 3.0 km")
    print("-" * 65)

    req = {
        "material_name": "Bricks",
        "condition": "GOOD",
        "quantity": 600,
        "requester_lat": 0.0,
        "requester_lon": 0.0,
    }

    # Three listings where nearest takes 400 + 300 = 700 (leftover 100),
    # but exact subset search finds 300 + 300 = 600 (leftover 0)
    # Using small coordinates corresponding to exact distances (1 deg lat ~= 111 km, so ~0.009 deg/km)
    km_to_deg = 1.0 / 111.0
    counter_listings = [
        {"id": 101, "site_name": "Site 1", "material_name": "Bricks", "quantity": 400, "price_per_unit": 5.0, "condition": "GOOD", "allow_partial": 0, "latitude": 1.0 * km_to_deg, "longitude": 0.0},
        {"id": 102, "site_name": "Site 2", "material_name": "Bricks", "quantity": 300, "price_per_unit": 5.0, "condition": "GOOD", "allow_partial": 0, "latitude": 2.0 * km_to_deg, "longitude": 0.0},
        {"id": 103, "site_name": "Site 3", "material_name": "Bricks", "quantity": 300, "price_per_unit": 5.0, "condition": "GOOD", "allow_partial": 0, "latitude": 3.0 * km_to_deg, "longitude": 0.0},
    ]

    result = find_best_plans(req, counter_listings)

    print("Heuristic Outcome (Nearest-First Greedy):")
    nearest_plan = next((p for p in result["plans"] if p.get("label") == "Nearest-First"), result["plans"][0])
    print(f"  Plan: {nearest_plan['summary']}")
    print(f"  Leftover: {nearest_plan['leftover']} units | Cumulative Distance: {nearest_plan['total_distance']} km")

    print("\nBounded Exact Search (Exhaustive Subset Exploration):")
    if result["brute_force"]:
        bf = result["brute_force"]
        print(f"  Plan: {bf['summary']}")
        print(f"  Leftover: {bf['leftover']} units | Cumulative Distance: {bf['total_distance']} km")

    print("\nAlgorithmic Takeaway:")
    print("  Greedy nearest-first commits locally to the closest supplier (Site 1 @ 1km),")
    print("  forcing an over-purchase of 700 units (100 leftover).")
    print("  The bounded exact check evaluates all combinations and discovers that")
    print("  Site 2 (300) + Site 3 (300) gives an exact 0-leftover match (600 units).")
    print("=" * 65)

def main():
    conn = get_standalone_db()
    requirement, listings = get_db_scenario(conn)
    conn.close()

    result = find_best_plans(requirement, listings)

    print("=" * 65)
    print(" PART 1: BENCHMARK 1,000-BRICKS MATCHING PIPELINE")
    print("=" * 65)
    print(f"Requirement: {requirement['quantity']} {requirement['material_name']} (Condition: {requirement['condition']})")
    print(f"Requester Coordinates: ({requirement['requester_lat']}, {requirement['requester_lon']})\n")

    for step in result["steps"]:
        print(f"[{step['stage']}] {step['concept']} – {step['complexity']}")
        print(f"   Input : {step['input']}")
        print(f"   Output: {step['output']}")
        print(f"   Note  : {step['explanation']}\n")

    print("--- Ranked Plans (leftover, distance, suppliers) ---")
    for i, plan in enumerate(result["plans"], start=1):
        print(f"{i}. [{plan.get('label', 'Plan')}] {plan['summary']}")

    if result["single_fit"]:
        sf = result["single_fit"]
        print(f"\nBest single-listing fit (Binary Search): id={sf.get('id')} qty={sf.get('quantity')}")
    else:
        print("\nNo single listing can satisfy the requirement alone.")

    # Run the counter-example demonstration
    run_counter_example()

if __name__ == "__main__":
    main()
