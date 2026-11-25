# heap.py – simple MinHeap implementation
"""A minimal heap built on a plain Python list.
All operations are O(log n) except ``peek`` which is O(1).
The heap stores arbitrary objects; the ordering key is the tuple
``(leftover, total_distance)`` as required by the matching algorithm.
"""

class MinHeap:
    """Min‑heap where the smallest element (according to Python's tuple ordering) is at index 0.
    No ``heapq`` usage – we implement the classic sift‑up / sift‑down logic.
    """

    def __init__(self):
        self._data = []

    # ----- Helper methods -------------------------------------------------
    def _parent(self, idx):
        return (idx - 1) // 2 if idx > 0 else None

    def _left(self, idx):
        left = 2 * idx + 1
        return left if left < len(self._data) else None

    def _right(self, idx):
        right = 2 * idx + 2
        return right if right < len(self._data) else None

    def _swap(self, i, j):
        self._data[i], self._data[j] = self._data[j], self._data[i]

    # ----- Public API -----------------------------------------------------
    def push(self, item):
        """Insert ``item`` into the heap.
        Complexity: O(log n)
        """
        self._data.append(item)
        self._sift_up(len(self._data) - 1)

    def pop(self):
        """Remove and return the smallest element.
        Complexity: O(log n)
        Raises ``IndexError`` if the heap is empty.
        """
        if not self._data:
            raise IndexError("pop from empty heap")
        top = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            self._sift_down(0)
        return top

    def peek(self):
        """Return the smallest element without removing it.
        Complexity: O(1)
        """
        if not self._data:
            raise IndexError("peek from empty heap")
        return self._data[0]

    def __len__(self):
        return len(self._data)

    # ----- Heap mechanics -------------------------------------------------
    def _sift_up(self, idx):
        while idx > 0:
            parent = self._parent(idx)
            if self._data[idx] < self._data[parent]:
                self._swap(idx, parent)
                idx = parent
            else:
                break

    def _sift_down(self, idx):
        while True:
            left = self._left(idx)
            right = self._right(idx)
            smallest = idx
            if left is not None and self._data[left] < self._data[smallest]:
                smallest = left
            if right is not None and self._data[right] < self._data[smallest]:
                smallest = right
            if smallest != idx:
                self._swap(idx, smallest)
                idx = smallest
            else:
                break
