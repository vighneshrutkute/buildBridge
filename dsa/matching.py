"""matching.py – Simple 6-concept DSA matching pipeline for BuildBridge.

Concepts used (no built-in sorted(), list.sort(), or heapq):
  1. Filtering     – Keep only active listings matching material & condition
  2. Distance      – Approximate distance between two cities from lat/lon (km)
  3. Merge sort    – Order listings by nearest city (ties: larger qty, then id)
  4. Greedy method – Build up to 3 plans (nearest, largest, smallest)
  5. Min-heap      – Rank plans by (leftover, total_distance, suppliers)
  6. Binary search – Find the smallest single listing that is big enough
"""
from .filtering import filter_listings, _get_val
from .sorting import merge_sort
from .searching import binary_search_best_fit
from .heap import MinHeap
from .geo import city_distance_km, format_city_distance


def _attach_distance(listing, req_lat, req_lon):
    """Distance formula (Haversine): approximate km between requester and supplier cities."""
    lat = float(_get_val(listing, "latitude", "Latitude", default=0.0))
    lon = float(_get_val(listing, "longitude", "Longitude", default=0.0))
    copy = dict(listing)
    copy["_distance"] = city_distance_km(req_lat, req_lon, lat, lon)
    copy["distance_label"] = format_city_distance(copy["_distance"])
    return copy


def _format_list_preview(items, limit=6):
    """Short readable before/after summary of listings for logs & Judge Console."""
    if not items:
        return "None (0 items)"
    parts = []
    for it in items[:limit]:
        name = _get_val(it, "site_name", "Site_Name") or f"Site #{_get_val(it, 'id', 'Material_ID')}"
        qty = int(_get_val(it, "quantity", "Quantity", default=0))
        dist = it.get("_distance")
        if dist is not None:
            d_txt = "Same city" if int(dist) == 0 else f"≈ {int(dist)} km"
            parts.append(f"{name}: {qty}u @ {d_txt}")
        else:
            parts.append(f"{name}: {qty}u")
    if len(items) > limit:
        parts.append(f"... (+{len(items) - limit} more)")
    return ", ".join(parts)


def _greedy_build(sorted_listings, required_qty):
    """Greedy method: go down a sorted list taking from each supplier until need is met."""
    used = []
    total_qty = 0
    total_distance = 0
    total_price = 0.0

    for item in sorted_listings:
        if total_qty >= required_qty:
            break

        avail = int(_get_val(item, "quantity", "Quantity", default=0))
        if avail <= 0:
            continue

        allow_partial = bool(int(_get_val(item, "allow_partial", "Allow_Partial", default=1)))
        price = float(_get_val(item, "price_per_unit", "Price", default=0.0))
        dist = int(item.get("_distance", 0))
        still_needed = required_qty - total_qty

        if avail >= still_needed:
            taken = still_needed if allow_partial else avail
        else:
            taken = avail

        chosen = dict(item)
        chosen["allocated_quantity"] = taken
        chosen["subtotal_price"] = round(taken * price, 2)
        used.append(chosen)

        total_qty += taken
        total_distance += dist
        total_price += chosen["subtotal_price"]

    leftover = total_qty - required_qty
    return {
        "used": used,
        "total_qty": total_qty,
        "leftover": leftover,
        "total_distance": int(total_distance),
        "total_price": round(total_price, 2),
        "fulfilled": total_qty >= required_qty,
        "num_suppliers": len(used),
    }


def _plan_summary(plan):
    """Human-readable summary line for a supplier plan."""
    parts = []
    for s in plan.get("used", []):
        name = _get_val(s, "site_name", "Site_Name") or f"Site #{_get_val(s, 'id', 'Material_ID')}"
        qty = s.get("allocated_quantity", _get_val(s, "quantity", "Quantity", default=0))
        parts.append(f"{name} ({qty})")
    chain = " + ".join(parts) if parts else "None"
    return f"{chain} = {plan['total_qty']}, leftover {plan['leftover']}"


def _plan_signature(plan):
    """Deduplication signature based on chosen supplier IDs and quantities."""
    return tuple(
        (_get_val(item, "id", "Material_ID"), item.get("allocated_quantity", 0))
        for item in plan.get("used", [])
    )


def find_best_plans(requirement, listings):
    """Run the 6-step smart matching pipeline and return up to 3 ranked plans."""
    steps = []
    req_material = requirement.get("material_name")
    req_condition = requirement.get("condition")
    req_qty = int(requirement.get("quantity", 0))
    req_lat = float(requirement.get("requester_lat", 0.0))
    req_lon = float(requirement.get("requester_lon", 0.0))

    # Step 1: Filtering – drop listings with wrong material, wrong condition, or sold out.
    filtered = filter_listings(
        listings,
        material_name=req_material,
        condition=req_condition,
        requester_user_id=requirement.get("requester_user_id"),
        requester_site_id=requirement.get("requester_site_id"),
        max_distance_km=requirement.get("max_distance_km"),
        requester_lat=req_lat,
        requester_lon=req_lon,
        status_active_only=True,
    )
    steps.append({
        "stage": "Filtering",
        "concept": "Filtering",
        "explanation": "Drop listings with the wrong material or condition, or sold out.",
        "input": _format_list_preview(listings),
        "output": _format_list_preview(filtered),
    })

    if not filtered:
        return {"plans": [], "single_fit": None, "steps": steps}

    # Step 2: Distance formula (Haversine) – approximate city-to-city km.
    with_distance = [_attach_distance(lst, req_lat, req_lon) for lst in filtered]
    steps.append({
        "stage": "Distance formula",
        "concept": "Distance formula",
        "explanation": "Compute approximate distance between two cities from their latitude and longitude using the Haversine formula.",
        "input": f"{len(filtered)} matching listings for requester city",
        "output": _format_list_preview(with_distance),
    })

    # Step 3: Merge sort – order by nearest city (ties: larger qty first, then listing ID) and by quantity.
    nearest_sorted = merge_sort(
        with_distance,
        key=lambda x: (
            int(x.get("_distance", 0)),
            -int(_get_val(x, "quantity", "Quantity", default=0)),
            int(_get_val(x, "id", "Material_ID", default=0)),
        ),
        reverse=False,
    )
    largest_sorted = merge_sort(
        with_distance,
        key=lambda x: (-int(_get_val(x, "quantity", "Quantity", default=0)), int(x.get("_distance", 0)), int(_get_val(x, "id", "Material_ID", default=0))),
        reverse=False,
    )
    smallest_sorted = merge_sort(
        with_distance,
        key=lambda x: (int(_get_val(x, "quantity", "Quantity", default=0)), int(x.get("_distance", 0)), int(_get_val(x, "id", "Material_ID", default=0))),
        reverse=False,
    )
    steps.append({
        "stage": "Merge sort",
        "concept": "Merge sort",
        "explanation": "Order listings by nearest city (ties broken by larger quantity, then ID) using O(n log n) merge sort.",
        "input": _format_list_preview(with_distance),
        "output": _format_list_preview(nearest_sorted),
    })

    # Step 4: Greedy method – build plans by walking down sorted lists until need is met.
    candidates = [
        ("Nearest-First", _greedy_build(nearest_sorted, req_qty)),
        ("Largest-First", _greedy_build(largest_sorted, req_qty)),
        ("Smallest-First", _greedy_build(smallest_sorted, req_qty)),
    ]
    steps.append({
        "stage": "Greedy method",
        "concept": "Greedy method",
        "explanation": "Go down each sorted list taking from suppliers until the required quantity is met.",
        "input": f"Need {req_qty} units from 3 sorted orderings",
        "output": " | ".join(f"{lbl}: {_plan_summary(pl)}" for lbl, pl in candidates),
    })

    # Step 5: Min-heap (priority queue) – keep the best plan on top (least leftover, shortest cumulative distance).
    heap = MinHeap()
    seen = set()
    for idx, (label, plan) in enumerate(candidates):
        sig = _plan_signature(plan)
        if sig in seen:
            continue
        seen.add(sig)
        plan["label"] = label
        penalty = 0 if plan["fulfilled"] else 1
        leftover_score = plan["leftover"] if plan["fulfilled"] else abs(plan["leftover"])
        rank_key = (penalty, leftover_score, int(plan["total_distance"]), plan["num_suppliers"], idx)
        heap.push((rank_key, plan))

    ranked_plans = []
    while len(heap) > 0:
        _, plan = heap.pop()
        plan["summary"] = _plan_summary(plan)
        ranked_plans.append(plan)

    steps.append({
        "stage": "Min-heap (priority queue)",
        "concept": "Min-heap (priority queue)",
        "explanation": "Keep the best plan on top: least leftover first, then shortest cumulative city-to-city distance.",
        "input": f"{len(candidates)} candidate plans",
        "output": f"Best: {ranked_plans[0]['summary']} (≈ {ranked_plans[0]['total_distance']} km)" if ranked_plans else "No plans",
    })

    # Step 6: Binary search – find the smallest single listing that is big enough.
    best_single = binary_search_best_fit(smallest_sorted, req_qty)
    if best_single:
        bs_name = _get_val(best_single, "site_name", "Site_Name") or f"Site #{_get_val(best_single, 'id', 'Material_ID')}"
        bs_qty = _get_val(best_single, "quantity", "Quantity", default=0)
        bs_out = f"{bs_name} ({bs_qty} units)"
    else:
        bs_out = "No single supplier has enough"

    steps.append({
        "stage": "Binary search",
        "concept": "Binary search",
        "explanation": "Find the smallest single listing that covers the requirement on its own.",
        "input": _format_list_preview(smallest_sorted),
        "output": bs_out,
    })

    return {
        "plans": ranked_plans[:3],
        "single_fit": best_single,
        "steps": steps,
    }
