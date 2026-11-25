"""test_matching.py – Unit test suite for BuildBridge matching pipeline.

Test coverage (per specification section 9):
  1. The 1,000-bricks benchmark scenario (Site D + Site A optimal match)
  2. The greedy-limitation counter-example (nearest vs exact subset)
  3. No supplier available (empty candidate pool or zero matches)
  4. Insufficient total quantity (unfulfilled demand handling)
  5. Distance/leftover ties resolution (deterministic tie-breaking)
  6. Condition filter compliance (strict matching and ANY wildcard)
  7. Partial-take behavior (allow_partial=1 vs allow_partial=0)
"""
import unittest
from dsa.matching import find_best_plans
from dsa.filtering import filter_listings

class TestMatchingPipeline(unittest.TestCase):

    def setUp(self):
        # 1 deg latitude ~ 111.13 km; 0.009 deg ~ 1.0 km
        self.km_to_deg = 1.0 / 111.13

    def test_benchmark_1000_bricks(self):
        """Verify 1,000-bricks benchmark yields Site D (400) + Site A (600) = 1,000."""
        req = {
            "material_name": "Bricks",
            "condition": "GOOD",
            "quantity": 1000,
            "requester_lat": 15.8500,
            "requester_lon": 74.5000,
        }
        listings = [
            {"id": 1, "site_name": "Site A", "material_name": "Bricks", "quantity": 600, "condition": "GOOD", "allow_partial": 1, "latitude": 15.8720, "longitude": 74.5150, "price_per_unit": 5.0},
            {"id": 2, "site_name": "Site B", "material_name": "Bricks", "quantity": 300, "condition": "GOOD", "allow_partial": 1, "latitude": 15.8850, "longitude": 74.5300, "price_per_unit": 5.0},
            {"id": 3, "site_name": "Site C", "material_name": "Bricks", "quantity": 500, "condition": "GOOD", "allow_partial": 1, "latitude": 15.9100, "longitude": 74.5450, "price_per_unit": 5.0},
            {"id": 4, "site_name": "Site D", "material_name": "Bricks", "quantity": 400, "condition": "GOOD", "allow_partial": 1, "latitude": 15.8640, "longitude": 74.5100, "price_per_unit": 5.0},
        ]

        result = find_best_plans(req, listings)
        self.assertTrue(len(result["plans"]) >= 1)
        best = result["plans"][0]

        # Best plan should be 1000 units with 0 leftover
        self.assertEqual(best["total_qty"], 1000)
        self.assertEqual(best["leftover"], 0)
        self.assertTrue(best["fulfilled"])

        # Suppliers used should be Site D and Site A
        used_names = [s.get("site_name") for s in best["used"]]
        self.assertIn("Site D", used_names)
        self.assertIn("Site A", used_names)
        self.assertEqual(len(used_names), 2)
        # Distance should be ~4.8 km
        self.assertAlmostEqual(best["total_distance"], 4.81, delta=0.5)

    def test_greedy_limitation_counter_example(self):
        """Verify counter-example where nearest-first over-purchases but exact subset finds 0 leftover."""
        req = {
            "material_name": "Bricks",
            "condition": "GOOD",
            "quantity": 600,
            "requester_lat": 0.0,
            "requester_lon": 0.0,
        }
        # Discrete whole lots (allow_partial = 0)
        listings = [
            {"id": 1, "site_name": "Site 1", "material_name": "Bricks", "quantity": 400, "condition": "GOOD", "allow_partial": 0, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
            {"id": 2, "site_name": "Site 2", "material_name": "Bricks", "quantity": 300, "condition": "GOOD", "allow_partial": 0, "latitude": 2.0 * self.km_to_deg, "longitude": 0.0},
            {"id": 3, "site_name": "Site 3", "material_name": "Bricks", "quantity": 300, "condition": "GOOD", "allow_partial": 0, "latitude": 3.0 * self.km_to_deg, "longitude": 0.0},
        ]

        result = find_best_plans(req, listings)
        # Nearest plan
        nearest_plan = next((p for p in result["plans"] if p.get("label") == "Nearest-First"), None)
        self.assertIsNotNone(nearest_plan)
        # Nearest takes 400 + 300 = 700 (leftover 100)
        self.assertEqual(nearest_plan["total_qty"], 700)
        self.assertEqual(nearest_plan["leftover"], 100)

        # Exact subset search finds 300 + 300 = 600 (leftover 0)
        bf = result["brute_force"]
        self.assertIsNotNone(bf)
        self.assertEqual(bf["total_qty"], 600)
        self.assertEqual(bf["leftover"], 0)

    def test_no_supplier_available(self):
        """Test with empty listings or listings of completely different material."""
        req = {
            "material_name": "Timber",
            "condition": "NEW",
            "quantity": 50,
            "requester_lat": 15.85,
            "requester_lon": 74.5,
        }
        listings = [
            {"id": 1, "material_name": "Cement", "quantity": 100, "condition": "NEW", "latitude": 15.86, "longitude": 74.51},
        ]
        result = find_best_plans(req, listings)
        self.assertEqual(len(result["plans"]), 0)
        self.assertIsNone(result["single_fit"])
        self.assertIsNone(result["brute_force"])

    def test_insufficient_total_quantity(self):
        """Test when sum of all available candidates is less than required."""
        req = {
            "material_name": "Steel",
            "condition": "GOOD",
            "quantity": 1000,
            "requester_lat": 15.85,
            "requester_lon": 74.5,
        }
        listings = [
            {"id": 1, "site_name": "S1", "material_name": "Steel", "quantity": 200, "condition": "GOOD", "allow_partial": 1, "latitude": 15.86, "longitude": 74.51},
            {"id": 2, "site_name": "S2", "material_name": "Steel", "quantity": 300, "condition": "GOOD", "allow_partial": 1, "latitude": 15.87, "longitude": 74.52},
        ]
        result = find_best_plans(req, listings)
        self.assertTrue(len(result["plans"]) >= 1)
        plan = result["plans"][0]
        # Total collected is 500, requirement was 1000, leftover is -500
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
        # Must execute without comparing dicts or throwing TypeError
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
        # Filter for NEW
        filtered_new = filter_listings(listings, material_name="Tiles", condition="NEW")
        self.assertEqual(len(filtered_new), 1)
        self.assertEqual(filtered_new[0]["id"], 1)

        # Filter with ANY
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

        # Case 1: allow_partial = 1
        listings_partial = [
            {"id": 1, "material_name": "Bricks", "quantity": 800, "condition": "GOOD", "allow_partial": 1, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
        ]
        res_part = find_best_plans(req, listings_partial)
        self.assertEqual(res_part["plans"][0]["total_qty"], 500)
        self.assertEqual(res_part["plans"][0]["leftover"], 0)
        self.assertEqual(res_part["plans"][0]["used"][0]["allocated_quantity"], 500)

        # Case 2: allow_partial = 0
        listings_no_part = [
            {"id": 2, "material_name": "Bricks", "quantity": 800, "condition": "GOOD", "allow_partial": 0, "latitude": 1.0 * self.km_to_deg, "longitude": 0.0},
        ]
        res_no_part = find_best_plans(req, listings_no_part)
        self.assertEqual(res_no_part["plans"][0]["total_qty"], 800)
        self.assertEqual(res_no_part["plans"][0]["leftover"], 300)
        self.assertEqual(res_no_part["plans"][0]["used"][0]["allocated_quantity"], 800)

if __name__ == "__main__":
    unittest.main()
