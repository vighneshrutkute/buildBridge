"""tests/test_round5.py – Round 5 validation tests:
  - No map, Leaflet, geolocation, or Dijkstra anywhere in code/pages/assets
  - /map redirects cleanly to /listings
  - Offline city & state validation + full address + optional 6-digit pincode
  - Address privacy (logged-in vs guest)
  - City-to-city distance ('Same city' vs '≈ N km (city to city)'), Nearest first tie-breaking, and distance filters
  - 1,000-bricks Hyderabad metro cluster produces D + A = 1,000
"""
import re
import unittest
from pathlib import Path
from app import create_app
from db import get_standalone_db
from seed import run_schema, seed_database
from dsa.geo import format_city_distance, city_distance_km
from dsa.matching import find_best_plans

BASE_DIR = Path(__file__).resolve().parent.parent


class TestRound5CityMatchingAndNoMap(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        conn = get_standalone_db()
        run_schema(conn, reset=True)
        seed_database(conn)
        conn.close()

    def setUp(self):
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test-round5-key', 'JUDGE_PIN': 'bridge2026'})
        self.client = self.app.test_client()

    def test_map_redirects_to_browse_and_no_leaflet_or_tiles(self):
        res = self.client.get('/map')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/listings', res.headers['Location'])

        for route in ['/', '/listings', '/listings/1', '/requests', '/requests/1', '/about', '/credits', '/auth/register']:
            html = self.client.get(route).get_data(as_text=True).lower()
            self.assertNotIn('leaflet', html, f'Leaflet found in {route}')
            self.assertNotIn('openstreetmap', html, f'OpenStreetMap tile URL found in {route}')
            self.assertNotIn('navigator.geolocation', html, f'Geolocation found in {route}')

        js = self.client.get('/static/js/app.js').get_data(as_text=True).lower()
        self.assertNotIn('navigator.geolocation', js)
        self.assertNotIn('leaflet', js)

    def test_no_dijkstra_or_graph_code_in_repo(self):
        for folder in [BASE_DIR, BASE_DIR / 'dsa', BASE_DIR / 'templates', BASE_DIR / 'static' / 'js', BASE_DIR / 'static' / 'css']:
            for p in folder.iterdir():
                if not p.is_file() or p.suffix not in ('.py', '.html', '.js', '.css'):
                    continue
                content = p.read_text(encoding='utf-8', errors='ignore')
                self.assertIsNone(re.search(r'\bdijkstra\b', content, re.I), f'Dijkstra found in {p}')
                self.assertIsNone(re.search(r'\badjacency\b', content, re.I), f'Adjacency found in {p}')

    def test_city_and_state_validation_on_register(self):
        with self.client.session_transaction() as sess:
            sess['_csrf_token'] = 'csrf-r5'

        # Unlisted city / mismatched state rejected
        bad_res = self.client.post('/auth/register', data={
            'csrf_token': 'csrf-r5',
            'name': 'Bad City User',
            'email': 'badcity@test.in',
            'phone': '+91 98000 00001',
            'organisation': 'Bad Co',
            'state': 'Maharashtra',
            'city': 'Hyderabad',  # Hyderabad is Telangana, not Maharashtra
            'address': 'Plot 1, Main Road',
            'pincode': '400001',
            'password': 'Password123!',
            'confirm': 'Password123!',
        }, follow_redirects=True)
        self.assertIn(b'valid State and matching City', bad_res.data)

        # Invalid pincode rejected
        bad_pin = self.client.post('/auth/register', data={
            'csrf_token': 'csrf-r5',
            'name': 'Bad Pin User',
            'email': 'badpin@test.in',
            'phone': '+91 98000 00002',
            'organisation': 'Pin Co',
            'state': 'Karnataka',
            'city': 'Belagavi',
            'address': 'Plot 2, Udyambag',
            'pincode': '12',
            'password': 'Password123!',
            'confirm': 'Password123!',
        }, follow_redirects=True)
        self.assertIn(b'6-digit', bad_pin.data)

        # Valid Belagavi, Karnataka registration succeeds and hides raw lat/lon in UI
        good_res = self.client.post('/auth/register', data={
            'csrf_token': 'csrf-r5',
            'name': 'Valid Belagavi Builder',
            'email': 'belagavi@test.in',
            'phone': '+91 98000 00003',
            'organisation': 'Belagavi Builders',
            'state': 'Karnataka',
            'city': 'Belagavi',
            'address': 'Plot 19, Udyambag Industrial Estate, Belagavi',
            'pincode': '590008',
            'password': 'Password123!',
            'confirm': 'Password123!',
        }, follow_redirects=True)
        self.assertEqual(good_res.status_code, 200)
        self.assertIn(b'Welcome to BuildBridge', good_res.data)
        self.client.get('/auth/logout')

    def test_address_privacy_for_guests_vs_logged_in(self):
        guest_html = self.client.get('/listings/1').get_data(as_text=True)
        self.assertIn('Log in to view full address', guest_html)
        self.assertNotIn('Plot 14, Prashant Nagar Industrial Estate', guest_html)
        self.assertNotIn('Coordinates:', guest_html)

        self.client.post('/auth/login', data={'email': 'ramesh@deccaninfra.in', 'password': 'BuilderPass123!'}, follow_redirects=True)
        user_html = self.client.get('/listings/1').get_data(as_text=True)
        self.assertIn('Plot 14, Prashant Nagar Industrial Estate', user_html)
        self.assertNotIn('Coordinates:', user_html)
        self.client.get('/auth/logout')

    def test_distance_formatting_and_browse_nearest_first_filter(self):
        self.assertEqual(format_city_distance(0), 'Same city')
        self.assertEqual(format_city_distance(12), '≈ 12 km (city to city)')
        self.assertEqual(city_distance_km(17.3840, 78.4564, 17.3669, 78.5242), 7)

        # Same city filter near Kukatpally returns Same city items only
        res_same = self.client.get('/listings?near_state=Telangana&near_city=Kukatpally&dist=0&sort=distance_asc')
        html_same = res_same.get_data(as_text=True)
        self.assertEqual(res_same.status_code, 200)
        self.assertIn('Same city', html_same)
        self.assertNotIn('Mumbai', html_same)

        # Nearest first near Hyderabad lists Gaddi Annaram (Site D, 7 km) and Kukatpally (Site A, 12 km)
        res_hyd = self.client.get('/listings?near_state=Telangana&near_city=Hyderabad&dist=50&sort=distance_asc')
        html_hyd = res_hyd.get_data(as_text=True)
        self.assertIn('≈ 7 km (city to city)', html_hyd)
        self.assertIn('≈ 12 km (city to city)', html_hyd)

    def test_same_city_tie_break_larger_quantity_first_then_id(self):
        req = {"material_name": "Bricks", "condition": "GOOD", "quantity": 100, "requester_lat": 17.3840, "requester_lon": 78.4564}
        listings = [
            {"id": 10, "site_name": "Small Same", "material_name": "Bricks", "quantity": 200, "condition": "GOOD", "allow_partial": 1, "latitude": 17.3840, "longitude": 78.4564, "price_per_unit": 5.0},
            {"id": 11, "site_name": "Large Same", "material_name": "Bricks", "quantity": 600, "condition": "GOOD", "allow_partial": 1, "latitude": 17.3840, "longitude": 78.4564, "price_per_unit": 5.0},
        ]
        res = find_best_plans(req, listings)
        self.assertEqual(res['plans'][0]['used'][0]['site_name'], 'Large Same')

    def test_demo_bricks_gives_d_plus_a_1000(self):
        res_req = self.client.get('/requests/1').get_data(as_text=True)
        self.assertIn('Site D', res_req)
        self.assertIn('Site A', res_req)
        self.assertIn('Exact Fit (0 Leftover)', res_req)


if __name__ == '__main__':
    unittest.main()
