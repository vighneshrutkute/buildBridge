# test_heap.py – unit tests for MinHeap
import unittest
from dsa.heap import MinHeap

class TestMinHeap(unittest.TestCase):
    def test_push_pop_order(self):
        heap = MinHeap()
        items = [(5, 'a'), (2, 'b'), (8, 'c'), (1, 'd')]
        for it in items:
            heap.push(it)
        popped = [heap.pop() for _ in range(len(items))]
        self.assertEqual(popped, [(1, 'd'), (2, 'b'), (5, 'a'), (8, 'c')])

    def test_peek(self):
        heap = MinHeap()
        heap.push((3, 'x'))
        self.assertEqual(heap.peek(), (3, 'x'))
        heap.push((1, 'y'))
        self.assertEqual(heap.peek(), (1, 'y'))

    def test_len(self):
        heap = MinHeap()
        self.assertEqual(len(heap), 0)
        heap.push((10, 'z'))
        self.assertEqual(len(heap), 1)
        heap.pop()
        self.assertEqual(len(heap), 0)

    def test_pop_empty_raises(self):
        heap = MinHeap()
        with self.assertRaises(IndexError):
            heap.pop()

if __name__ == '__main__':
    unittest.main()
