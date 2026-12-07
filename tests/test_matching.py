"""test_matching.py – Unit test suite for BuildBridge 6-concept DSA matching pipeline."""
import unittest
from dsa.matching import find_best_plans
from dsa.filtering import filter_listings


class TestMatchingPipeline(unittest.TestCase):

    def setUp(self):
        self.km_to_deg = 1.0 / 111.13

    def test_benchmark_1000_bricks(self):
        """Verify 1,000-bricks benchmark yields Site D (400) + Site A (600) = 1,000, leftover 0."""
        req = {
            "material_name": "Bricks",
            "condition": "GOOD",
            "quantity": 1000,
            "requester_lat": 17.4435,
            "requester_lon": 78.3772,
        }
        listings = [
            {"id": 1, "site_name": "Site A", "material_name": "Bricks", "quantity": 600, "condition": "GOOD", "allow_partial": 1, "latitude": 17.4645, "longitude": 78.3620, "price_per_unit": 5.0},
            {"id": 2, "site_name": "Site B", "material_name": "Bricks", "quantity": 300, "condition": "GOOD", "allow_partial": 1, "latitude": 17.4400, "longitude": 78.3300, "price_per_unit": 5.0},
            {"id": 3, "site_name": "Site C", "material_name": "Bricks", "quantity": 500, "condition": "GOOD", "allow_partial": 1, "latitude": 17.4950, "longitude": 78.4100, "price_per_unit": 5.0},
            {"id": 4, "site_name": "Site D", "material_name": "Bricks", "quantity": 400, "condition": "GOOD", "allow_partial": 1, "latitude": 17.4485, "longitude": 78.3945, "price_per_unit": 5.0},
        ]

        result = find_best_plans(req, listings)
        self.assertTrue(len(result["plans"]) >= 1)
        self.assertNotIn("brute_force", result)
        best = result["plans"][0]

        self.assertEqual(best["total_qty"], 1000)
        self.assertEqual(best["leftover"], 0)
        self.assertTrue(best["fulfilled"])
        self.assertEqual([s.get("site_name") for s in best["used"]], ["Site D", "Site A"])

        # Binary search step says plainly when no single listing has enough
        bs_step = next((s for s in result["steps"] if s["stage"] == "Binary search"), None)
        self.assertIsNotNone(bs_step)
        self.assertIn("No single supplier has enough", bs_step["output"])

        # Confirm strictly 6 stages, zero brute force
        self.assertEqual(len(result["steps"]), 6)
        self.assertFalse(any("BRUTE" in s["stage"].upper() for s in result["steps"]))

    def test_three_greedy_orderings_ranked_by_heap(self):
        """Verify multiple greedy plans are ranked with smallest leftover on top."""
        req = {
            "material_name": "Bricks",
            "condition": "GOOD",
            "quantity": 600,
            "requester_lat": 0.0,
            "requester_lon": 0.0,
        }
        listings = [
            {"id": 1, "site_name": "Site 1", "material_name": "Bricks", "quantity": 400, "condition": "GOOD", "allow_partial": 0, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
            {"id": 2, "site_name": "Site 2", "material_name": "Bricks", "quantity": 300, "condition": "GOOD", "allow_partial": 0, "latitude": 2.0 * self.km_to_deg, "longitude": 0.0},
            {"id": 3, "site_name": "Site 3", "material_name": "Bricks", "quantity": 300, "condition": "GOOD", "allow_partial": 0, "latitude": 3.0 * self.km_to_deg, "longitude": 0.0},
        ]

        result = find_best_plans(req, listings)
        self.assertTrue(len(result["plans"]) >= 2)
        # Smallest-first picks 300 + 300 = 600 (leftover 0), ranked above Nearest-First (leftover 100)
        self.assertEqual(result["plans"][0]["leftover"], 0)
        self.assertLessEqual(result["plans"][0]["leftover"], result["plans"][1]["leftover"])

    def test_no_supplier_available(self):
        """Test with empty listings or listings of completely different material."""
        req = {
            "material_name": "Timber",
            "condition": "NEW",
            "quantity": 50,
            "requester_lat": 17.44,
            "requester_lon": 78.37,
        }
        listings = [
            {"id": 1, "material_name": "Cement", "quantity": 100, "condition": "NEW", "latitude": 17.45, "longitude": 78.38},
        ]
        result = find_best_plans(req, listings)
        self.assertEqual(len(result["plans"]), 0)
        self.assertIsNone(result["single_fit"])

    def test_insufficient_total_quantity(self):
        """Test when sum of all available candidates is less than required."""
        req = {
            "material_name": "Steel",
            "condition": "GOOD",
            "quantity": 1000,
            "requester_lat": 17.44,
            "requester_lon": 78.37,
        }
        listings = [
            {"id": 1, "site_name": "S1", "material_name": "Steel", "quantity": 200, "condition": "GOOD", "allow_partial": 1, "latitude": 17.45, "longitude": 78.38},
            {"id": 2, "site_name": "S2", "material_name": "Steel", "quantity": 300, "condition": "GOOD", "allow_partial": 1, "latitude": 17.46, "longitude": 78.39},
        ]
        result = find_best_plans(req, listings)
        self.assertTrue(len(result["plans"]) >= 1)
        plan = result["plans"][0]
        self.assertEqual(plan["total_qty"], 500)
        self.assertEqual(plan["leftover"], -500)
        self.assertFalse(plan["fulfilled"])

    def test_ties_resolution(self):
        """Test deterministic resolution when two plans have identical leftover and distance."""
        req = {
            "material_name": "Sand",
            "condition": "GOOD",
            "quantity": 10,
            "requester_lat": 0.0,
            "requester_lon": 0.0,
        }
        listings = [
            {"id": 1, "site_name": "Yard X", "material_name": "Sand", "quantity": 10, "condition": "GOOD", "allow_partial": 1, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
            {"id": 2, "site_name": "Yard Y", "material_name": "Sand", "quantity": 10, "condition": "GOOD", "allow_partial": 1, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
        ]
        result = find_best_plans(req, listings)
        self.assertTrue(len(result["plans"]) >= 1)
        self.assertEqual(result["plans"][0]["leftover"], 0)

    def test_condition_filter(self):
        """Verify strict condition filtering and ANY wildcard behavior."""
        listings = [
            {"id": 1, "material_name": "Tiles", "quantity": 50, "condition": "NEW"},
            {"id": 2, "material_name": "Tiles", "quantity": 50, "condition": "GOOD"},
            {"id": 3, "material_name": "Tiles", "quantity": 50, "condition": "SALVAGED"},
        ]
        filtered_new = filter_listings(listings, material_name="Tiles", condition="NEW")
        self.assertEqual(len(filtered_new), 1)
        self.assertEqual(filtered_new[0]["id"], 1)

        filtered_any = filter_listings(listings, material_name="Tiles", condition="ANY")
        self.assertEqual(len(filtered_any), 3)

    def test_partial_take_behavior(self):
        """Verify allow_partial=1 takes exact remaining amount, allow_partial=0 takes entire lot."""
        req = {
            "material_name": "Bricks",
            "condition": "GOOD",
            "quantity": 500,
            "requester_lat": 0.0,
            "requester_lon": 0.0,
        }

        listings_partial = [
            {"id": 1, "material_name": "Bricks", "quantity": 800, "condition": "GOOD", "allow_partial": 1, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
        ]
        res_part = find_best_plans(req, listings_partial)
        self.assertEqual(res_part["plans"][0]["total_qty"], 500)
        self.assertEqual(res_part["plans"][0]["leftover"], 0)
        self.assertEqual(res_part["plans"][0]["used"][0]["allocated_quantity"], 500)

        listings_no_part = [
            {"id": 2, "material_name": "Bricks", "quantity": 800, "condition": "GOOD", "allow_partial": 0, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
        ]
        res_no_part = find_best_plans(req, listings_no_part)
        self.assertEqual(res_no_part["plans"][0]["total_qty"], 800)
        self.assertEqual(res_no_part["plans"][0]["leftover"], 300)
        self.assertEqual(res_no_part["plans"][0]["used"][0]["allocated_quantity"], 800)


if __name__ == "__main__":
    unittest.main()
