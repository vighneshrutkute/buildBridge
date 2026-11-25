# searching.py – binary search for best‑fit listing
"""Binary‑search utilities for BuildBridge.
The function assumes the input list is **already sorted** by ``Quantity``
in ascending order and returns the *first* listing whose ``Quantity`` is
greater than or equal to ``needed_qty``. If none match, ``None`` is returned.
Complexity: O(log n)
"""

def binary_search_best_fit(sorted_listings, needed_qty):
    """Return the smallest listing with ``Quantity >= needed_qty``.
    ``sorted_listings`` is a list of dict‑like objects that contain a
    ``Quantity`` key. The list must be sorted **ascending** on that key.
    """
    low = 0
    high = len(sorted_listings) - 1
    result = None
    while low <= high:
        mid = (low + high) // 2
        qty = sorted_listings[mid].get("Quantity", 0)
        if qty >= needed_qty:
            result = sorted_listings[mid]
            high = mid - 1  # look for a smaller qualifying entry
        else:
            low = mid + 1
    return result
