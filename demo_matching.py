"""demo_matching.py – Readable CLI demonstration of the 6-step BuildBridge matching pipeline."""
from db import get_standalone_db
from dsa.matching import find_best_plans


def get_db_scenario(conn):
    """Load the Hyderabad Site R (1,000 Bricks) benchmark requirement and brick listings."""
    cur = conn.cursor()
    row = cur.execute("SELECT id, latitude, longitude FROM Sites WHERE name = 'Site R'").fetchone()
    if not row:
        raise RuntimeError("Site R not found. Run: python seed.py --reset")
    site_r_id, lat_r, lon_r = row[0], row[1], row[2]

    req_row = cur.execute(
        "SELECT material_name, preferred_condition, required_quantity FROM Requests WHERE site_id = ? AND material_name = 'Bricks'",
        (site_r_id,),
    ).fetchone()
    if not req_row:
        raise RuntimeError("Bricks requirement for Site R not found.")

    requirement = {
        "material_name": req_row[0],
        "condition": req_row[1],
        "quantity": req_row[2],
        "requester_lat": lat_r,
        "requester_lon": lon_r,
        "requester_site_id": site_r_id,
    }

    listings = [
        dict(r)
        for r in cur.execute("""
            SELECT m.id, m.site_id, s.name AS site_name, m.material_name, m.quantity,
                   m.price_per_unit, m.condition, m.allow_partial, s.latitude, s.longitude
            FROM Materials m
            JOIN Sites s ON m.site_id = s.id
            WHERE m.material_name = 'Bricks' AND m.status = 'Active'
        """).fetchall()
    ]
    return requirement, listings


def main():
    conn = get_standalone_db()
    requirement, listings = get_db_scenario(conn)
    conn.close()

    result = find_best_plans(requirement, listings)

    print("=" * 60)
    print(" BuildBridge Smart Matching (1,000 Bricks Demo)")
    print("=" * 60)
    print(f"Need: {requirement['quantity']} {requirement['material_name']} ({requirement['condition']})\n")

    for i, step in enumerate(result["steps"], start=1):
        print(f"{i}. {step['concept']}: {step['explanation']}")
        print(f"   Before: {step['input']}")
        print(f"   After : {step['output']}\n")

    print("--- Ranked Plans ---")
    for i, plan in enumerate(result["plans"], start=1):
        print(f"{i}. [{plan.get('label', 'Plan')}] {plan['summary']} (dist {plan['total_distance']} km)")

    if result["single_fit"]:
        sf = result["single_fit"]
        print(f"\nSingle-supplier option: {sf.get('site_name')} ({sf.get('quantity')} units)")
    else:
        print("\nSingle-supplier check: No single supplier has enough")

    if result["plans"]:
        print(f"\nBest plan: {result['plans'][0]['summary']}")


if __name__ == "__main__":
    main()
