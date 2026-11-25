# test_searching.py – unit tests for binary_search_best_fit
import unittest
from dsa.searching import binary_search_best_fit

class TestBinarySearch(unittest.TestCase):
    def setUp(self):
        # Create a sorted list of dicts with Quantity field
        self.listings = [
            {"Quantity": 100},
            {"Quantity": 200},
            {"Quantity": 300},
            {"Quantity": 400},
            {"Quantity": 500},
        ]

    def test_exact_match(self):
        result = binary_search_best_fit(self.listings, 300)
        self.assertIsNotNone(result)
        self.assertEqual(result["Quantity"], 300)

    def test_next_higher(self):
        result = binary_search_best_fit(self.listings, 350)
        self.assertIsNotNone(result)
        self.assertEqual(result["Quantity"], 400)

    def test_no_match(self):
        result = binary_search_best_fit(self.listings, 600)
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
