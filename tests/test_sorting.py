# test_sorting.py – unit tests for merge_sort
import unittest
from dsa.sorting import merge_sort

class TestMergeSort(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(merge_sort([]), [])

    def test_single(self):
        self.assertEqual(merge_sort([{'id':1}]), [{'id':1}])

    def test_numeric_ascending(self):
        data = [5, 2, 9, 1, 5]
        # wrap numbers in dicts for generic key usage
        items = [{'v': v} for v in data]
        sorted_items = merge_sort(items, key=lambda x: x['v'])
        self.assertEqual([i['v'] for i in sorted_items], sorted([5,2,9,1,5]))

    def test_descending(self):
        items = [{'v': v} for v in [1,3,2,4]]
        sorted_desc = merge_sort(items, key=lambda x: x['v'], reverse=True)
        self.assertEqual([i['v'] for i in sorted_desc], [4,3,2,1])

    def test_stability(self):
        # Two items with same key; original order should be preserved
        items = [{'k':1,'id':'a'}, {'k':1,'id':'b'}, {'k':0,'id':'c'}]
        sorted_items = merge_sort(items, key=lambda x: x['k'])
        self.assertEqual([i['id'] for i in sorted_items], ['c','a','b'])

if __name__ == '__main__':
    unittest.main()
