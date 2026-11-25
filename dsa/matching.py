"""matching.py – Core matching pipeline for BuildBridge (Smart Suggestions).

Orchestrates multi-supplier matching to fulfill material requirements with minimal
leftover and shortest cumulative transit distance.

Constraints:
  Strictly NO usage of sorted(), list.sort(), or heapq.
  Implemented using custom DSA structures:
    - merge_sort (stable O(n log n))
    - MinHeap (O(k log k))
    - binary_search_best_fit (O(log n))
    - haversine geodesic calculation
    - bounded subset search for n <= 12 (O(2^n))
"""
from .filtering import filter_listings, _get_val
from .sorting import merge_sort
from .searching import binary_search_best_fit
from .heap import MinHeap
from .geo import haversine

def _compute_distance(listing, requester_lat, requester_lon):
    """Calculate and attach geodesic distance from requester."""
    lat = _get_val(listing, "latitude", "Latitude", default=0.0)
    lon = _get_val(listing, "longitude", "Longitude", default=0.0)
    dist = haversine(requester_lat, requester_lon, lat, lon)
    listing["_distance"] = round(dist, 3)
    return listing

def _greedy_build(candidate_listings, required_qty):
    """Build a supplier plan by greedily accumulating from candidate_listings.

    Supports partial quantity allocation if the supplier allows partial orders
    (allow_partial == 1).

    Returns:
        dict: Plan summary with used suppliers, allocated quantities, totals.
    """
    used = []
    total_qty = 0
    total_distance = 0.0
    total_price = 0.0

    for lst in candidate_listings:
        if total_qty >= required_qty:
            break

        avail_qty = int(_get_val(lst, "quantity", "Quantity", default=0))
        if avail_qty <= 0:
            continue

        allow_partial = bool(int(_get_val(lst, "allow_partial", "Allow_Partial", default=1)))
        price_unit = float(_get_val(lst, "price_per_unit", "Price", default=0.0))
        dist = float(_get_val(lst, "_distance", default=0.0))
        needed_more = required_qty - total_qty

        if avail_qty >= needed_more:
            # Listing can cover all remaining needs
            allocated = needed_more if allow_partial else avail_qty
        else:
            # Take all available from this listing
            allocated = avail_qty

        # Store allocation record
        supplier_copy = dict(lst)
        supplier_copy["allocated_quantity"] = allocated
        supplier_copy["subtotal_price"] = round(allocated * price_unit, 2)
        used.append(supplier_copy)

        total_qty += allocated
        total_distance += dist
        total_price += supplier_copy["subtotal_price"]

    leftover = (total_qty - required_qty) if total_qty >= required_qty else (total_qty - required_qty)
    fulfilled = total_qty >= required_qty

    return {
        "used": used,
        "total_qty": total_qty,
        "leftover": leftover,
        "total_distance": round(total_distance, 2),
        "total_price": round(total_price, 2),
        "fulfilled": fulfilled,
        "num_suppliers": len(used),
    }

def _plan_summary(plan):
    """Generate human-readable summary string for a plan."""
    names_or_ids = []
    for p in plan.get("used", []):
        name = _get_val(p, "site_name", "Site_Name")
        if not name:
            mid = _get_val(p, "id", "Material_ID")
            name = f"Site #{mid}"
        alloc = p.get("allocated_quantity", _get_val(p, "quantity", "Quantity", default=0))
        names_or_ids.append(f"{name} ({alloc})")

    suppliers_str = " + ".join(names_or_ids) if names_or_ids else "None"
    return f"{suppliers_str} = {plan['total_qty']} units, leftover {plan['leftover']}, dist {plan['total_distance']}km"

def _plan_signature(plan):
    """Generate unique identifier for deduplicating plans."""
    supplier_items = []
    for item in plan.get("used", []):
        sid = _get_val(item, "id", "Material_ID")
        alloc = item.get("allocated_quantity", 0)
        supplier_items.append((sid, alloc))
    return tuple(supplier_items)

def find_best_plans(requirement, listings):
    """Execute complete matching pipeline.

    Parameters:
        requirement (dict):
            Keys: material_name, condition, quantity, requester_lat, requester_lon,
                  optional: requester_user_id, max_distance_km
        listings (list):
            List of listing dicts from database or test data.

    Returns:
        dict:
            plans: Ranked list of up to 3 optimal plans
            single_fit: Best single listing fit from binary search (or None)
            brute_force: Verification result from bounded exact search (if n <= 12)
            steps: Step-by-step trace of each algorithmic stage
    """
    steps = []

    req_material = requirement.get("material_name")
    req_condition = requirement.get("condition")
    req_qty = int(requirement.get("quantity", 0))
    requester_lat = float(requirement.get("requester_lat", 0.0))
    requester_lon = float(requirement.get("requester_lon", 0.0))
    requester_user_id = requirement.get("requester_user_id")
    requester_site_id = requirement.get("requester_site_id")
    max_dist = requirement.get("max_distance_km")

    # ------------------------------------------------------------------
    # Stage 1: FILTER listings – O(n)
    # ------------------------------------------------------------------
    filtered = filter_listings(
        listings,
        material_name=req_material,
        condition=req_condition,
        requester_user_id=requester_user_id,
        requester_site_id=requester_site_id,
        max_distance_km=max_dist,
        requester_lat=requester_lat,
        requester_lon=requester_lon,
        status_active_only=True,
    )

    steps.append({
        "stage": "FILTER",
        "concept": "filter listings by material and condition",
        "complexity": "O(n)",
        "input": f"{len(listings)} listings, material={req_material}, condition={req_condition}",
        "output": f"{len(filtered)} after filter",
        "explanation": "Simple linear scan keeps only matching rows.",
    })

    if not filtered:
        return {
            "plans": [],
            "single_fit": None,
            "brute_force": None,
            "steps": steps,
        }

    # ------------------------------------------------------------------
    # Stage 2: COMPUTE DISTANCES – O(n)
    # ------------------------------------------------------------------
    for lst in filtered:
        _compute_distance(lst, requester_lat, requester_lon)

    # ------------------------------------------------------------------
    # Stage 3: SORT (Three Orderings) – O(n log n) each
    # ------------------------------------------------------------------
    # 1. nearest-first (by _distance ascending)
    nearest_sorted = merge_sort(
        filtered,
        key=lambda x: _get_val(x, "_distance", default=0.0),
        reverse=False,
    )

    # 2. largest-first (by quantity descending)
    largest_sorted = merge_sort(
        filtered,
        key=lambda x: _get_val(x, "quantity", "Quantity", default=0),
        reverse=True,
    )

    # 3. smallest-first (by quantity ascending)
    smallest_sorted = merge_sort(
        filtered,
        key=lambda x: _get_val(x, "quantity", "Quantity", default=0),
        reverse=False,
    )

    steps.append({
        "stage": "SORT",
        "concept": "stable merge-sort used three times with different keys",
        "complexity": "O(n log n) each",
        "input": f"{len(filtered)} items",
        "output": "three sorted sequences (nearest, largest, smallest)",
        "explanation": "We need three different greedy orderings.",
    })

    # ------------------------------------------------------------------
    # Stage 4: GREEDY BUILDS – O(n) each
    # ------------------------------------------------------------------
    plan_nearest = _greedy_build(nearest_sorted, req_qty)
    plan_largest = _greedy_build(largest_sorted, req_qty)
    plan_smallest = _greedy_build(smallest_sorted, req_qty)

    raw_plans = [
        ("Nearest-First", plan_nearest),
        ("Largest-First", plan_largest),
        ("Smallest-First", plan_smallest),
    ]

    steps.append({
        "stage": "GREEDY",
        "concept": "three greedy builds using different orderings",
        "complexity": "O(n) each",
        "input": f"required_qty={req_qty}",
        "output": f"{len(raw_plans)} plans built",
        "explanation": "Iterate over sorted list until requirement is met.",
    })

    # ------------------------------------------------------------------
    # Stage 5: PRIORITY QUEUE RANKING – O(k log k) via MinHeap
    # ------------------------------------------------------------------
    heap = MinHeap()
    seen_signatures = set()
    unique_plans = []

    for idx, (label, plan) in enumerate(raw_plans):
        sig = _plan_signature(plan)
        if sig in seen_signatures:
            continue
        seen_signatures.add(sig)
        plan["label"] = label
        unique_plans.append(plan)

        # Ranking key:
        # 1. Unfulfilled penalty (0 if fulfilled else 1)
        # 2. Leftover amount (lower is better)
        # 3. Total distance (lower is better)
        # 4. Number of suppliers (fewer is better)
        # 5. Deterministic tie-breaker index (idx)
        penalty = 0 if plan["fulfilled"] else 1
        leftover_key = plan["leftover"] if plan["fulfilled"] else abs(plan["leftover"])
        rank_key = (
            penalty,
            leftover_key,
            round(plan["total_distance"], 3),
            plan["num_suppliers"],
            idx,
        )
        heap.push((rank_key, plan))

    ranked_plans = []
    while len(heap) > 0:
        _, p = heap.pop()
        p["summary"] = _plan_summary(p)
        ranked_plans.append(p)

    steps.append({
        "stage": "PRIORITY QUEUE",
        "concept": "rank plans by (leftover, total_distance, number_of_suppliers) using MinHeap",
        "complexity": "O(k log k) where k=3",
        "input": f"{len(unique_plans)} unique plans",
        "output": f"{len(ranked_plans)} ranked plans",
        "explanation": "Heap ensures smallest leftover first, tie-breaker distance and supplier count.",
    })

    # ------------------------------------------------------------------
    # Stage 6: BINARY SEARCH for single-listing fit – O(log n)
    # ------------------------------------------------------------------
    qty_sorted = merge_sort(
        filtered,
        key=lambda x: _get_val(x, "quantity", "Quantity", default=0),
        reverse=False,
    )
    best_single = binary_search_best_fit(qty_sorted, req_qty)

    steps.append({
        "stage": "BINARY SEARCH",
        "concept": "find smallest listing with quantity >= needed",
        "complexity": "O(log n)",
        "input": f"{len(qty_sorted)} sorted by quantity",
        "output": f"Material_ID={_get_val(best_single, 'id', 'Material_ID') if best_single else None}",
        "explanation": "Classic binary search on the quantity field.",
    })

    # ------------------------------------------------------------------
    # Stage 7: BOUNDED EXACT SUBSET SEARCH (n <= 12) – O(2^n)
    # ------------------------------------------------------------------
    brute = None
    if 0 < len(filtered) <= 12:
        best_plan = None
        best_rank = None

        def _subset_search(idx, cur_qty, cur_dist, cur_price, chosen):
            nonlocal best_plan, best_rank
            if cur_qty >= req_qty:
                leftover = cur_qty - req_qty
                rank = (leftover, round(cur_dist, 3), len(chosen))
                if best_rank is None or rank < best_rank:
                    best_rank = rank
                    used_items = []
                    for itm in chosen:
                        c = dict(itm)
                        c["allocated_quantity"] = _get_val(itm, "quantity", "Quantity", default=0)
                        c["subtotal_price"] = round(c["allocated_quantity"] * float(_get_val(itm, "price_per_unit", "Price", default=0.0)), 2)
                        used_items.append(c)
                    best_plan = {
                        "used": used_items,
                        "total_qty": cur_qty,
                        "leftover": leftover,
                        "total_distance": round(cur_dist, 2),
                        "total_price": round(cur_price, 2),
                        "fulfilled": True,
                        "num_suppliers": len(chosen),
                        "label": "Exact Subset Search",
                    }
                return

            if idx >= len(filtered):
                return

            # Branch 1: Include item idx
            itm = filtered[idx]
            qty = int(_get_val(itm, "quantity", "Quantity", default=0))
            dist = float(_get_val(itm, "_distance", default=0.0))
            price = float(_get_val(itm, "price_per_unit", "Price", default=0.0)) * qty

            _subset_search(
                idx + 1,
                cur_qty + qty,
                cur_dist + dist,
                cur_price + price,
                chosen + [itm],
            )

            # Branch 2: Exclude item idx
            _subset_search(idx + 1, cur_qty, cur_dist, cur_price, chosen)

        _subset_search(0, 0, 0.0, 0.0, [])
        brute = best_plan
        if brute:
            brute["summary"] = _plan_summary(brute)

        steps.append({
            "stage": "BRUTE FORCE",
            "concept": "exhaustive subset search (n<=12)",
            "complexity": "O(2^n)",
            "input": f"{len(filtered)} listings",
            "output": f"best leftover={brute['leftover'] if brute else 'N/A'}",
            "explanation": "Used to compare greedy heuristics against theoretical optimal.",
        })

    return {
        "plans": ranked_plans[:3],
        "single_fit": best_single,
        "brute_force": brute,
        "steps": steps,
    }
