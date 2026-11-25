# sorting.py – merge sort implementation
"""Sorting utilities for BuildBridge.
We implement a stable merge sort that works on any list of dict‑like
objects given a ``key`` function. No built‑in ``sorted`` or ``list.sort``
is used, per the specification.
Complexity: O(n log n) time, O(n) auxiliary space.
"""

def merge_sort(items, key=lambda x: x, reverse=False):
    """Return a new list sorted according to ``key``.
    ``key`` is a callable that extracts a comparable value from each item.
    ``reverse`` sorts descending when True.
    """
    n = len(items)
    if n <= 1:
        return items[:]  # shallow copy

    mid = n // 2
    left = merge_sort(items[:mid], key=key, reverse=reverse)
    right = merge_sort(items[mid:], key=key, reverse=reverse)

    # Merge step – stable
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        lv = key(left[i])
        rv = key(right[j])
        if (lv < rv and not reverse) or (lv > rv and reverse) or (lv == rv):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    # Append any leftovers
    while i < len(left):
        merged.append(left[i])
        i += 1
    while j < len(right):
        merged.append(right[j])
        j += 1
    return merged
