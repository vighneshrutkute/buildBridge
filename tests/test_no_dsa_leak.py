"""tests/test_no_dsa_leak.py – Enforces zero leak of DSA keywords in public UI & APIs.

Forbidden words in public views, scripts, styles, and public API responses:
  - heap
  - merge sort
  - greedy
  - binary search
  - haversine
  - algorithm
  - DSA
  - data structure
  - complexity
  - priority queue
  - O(n

Also verifies:
  - /judge, /judge/trace/1, /api/judge/* return 404 for unauthenticated guests and normal users.
  - /judge is accessible only after entering valid judge PIN.
"""
import re
import unittest
from app import create_app
from seed import seed_database, run_schema
from db import get_standalone_db

FORBIDDEN_PATTERNS = [
    r"\bheap\b",
    r"\bmerge\s+sort\b",
    r"\bgreedy\b",
    r"\bbinary\s+search\b",
    r"\bhaversine\b",
    r"\balgorithm\b",
    r"\bdsa\b",
    r"\bdata\s+structure\b",
    r"\bcomplexity\b",
    r"\bpriority\s+queue\b",
    r"O\(n",
]

PUBLIC_ROUTES = [
    "/",
    "/listings",
    "/listings/1",
    "/requests",
    "/requests/1",
    "/categories",
    "/how-it-works",
    "/impact",
    "/about",
    "/faq",
    "/contact",
    "/terms",
    "/privacy",
    "/auth/login",
    "/auth/register",
    "/static/css/style.css",
    "/static/js/app.js",
    "/static/js/realtime.js",
]

class TestNoDsaLeak(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        conn = get_standalone_db()
        run_schema(conn, reset=True)
        seed_database(conn)
        conn.close()

    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-secret-key',
            'JUDGE_PIN': 'bridge2026',
        })
        self.client = self.app.test_client()

    def _check_no_forbidden(self, text, source_desc):
        for pattern in FORBIDDEN_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            self.assertIsNone(
                match,
                f"Forbidden word matching '{pattern}' found in {source_desc}: '{match.group(0) if match else ''}'"
            )

    def test_public_routes_as_guest(self):
        """Verify no DSA keywords in any public page or asset when accessed by guests."""
        for route in PUBLIC_ROUTES:
            res = self.client.get(route)
            self.assertIn(res.status_code, (200, 304), f"Failed route {route}")
            content = res.get_data(as_text=True)
            self._check_no_forbidden(content, f"Guest route {route}")

    def test_public_routes_as_logged_in_user(self):
        """Verify no DSA keywords in public pages when logged in as normal user."""
        # Log in as normal user
        self.client.post('/auth/login', data={
            'email': 'ramesh@deccaninfra.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)

        user_routes = [r for r in PUBLIC_ROUTES if r not in ("/auth/login", "/auth/register")] + [
            "/listings/new",
            "/requests/new",
            "/auth/profile",
            "/exchanges",
        ]
        for route in user_routes:
            res = self.client.get(route)
            self.assertIn(res.status_code, (200, 304), f"Failed user route {route}")
            content = res.get_data(as_text=True)
            self._check_no_forbidden(content, f"Logged-in user route {route}")

    def test_api_match_response_no_dsa_leak_for_public(self):
        """Ensure /api/match returns plans without exposing algorithm steps or brute_force."""
        res = self.client.post('/api/match', json={'material': 'Bricks', 'quantity': 1000, 'condition': 'GOOD'})
        if res.status_code == 400 or res.status_code == 405:
            res = self.client.post('/api/match', data={'material': 'Bricks', 'quantity': 1000, 'condition': 'GOOD'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertNotIn("steps", data)
        self.assertNotIn("brute_force", data)
        raw_text = res.get_data(as_text=True)
        self._check_no_forbidden(raw_text, "Public /api/match response")

    def test_judge_routes_404_for_guest_and_user(self):
        """Verify /judge and judge subroutes return 404 for unauthenticated callers."""
        forbidden_judge_paths = [
            "/judge",
            "/judge/trace/1",
            "/judge/visualizer",
            "/api/judge/run-step",
            "/dsa-lab",
        ]
        # Guest checks
        for path in forbidden_judge_paths:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 404, f"Path {path} did not return 404 for guest")

        # Normal user checks
        self.client.post('/auth/login', data={
            'email': 'ramesh@deccaninfra.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)
        for path in forbidden_judge_paths:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 404, f"Path {path} did not return 404 for normal user")

    def test_judge_unlock_with_pin(self):
        """Verify judge portal is accessible only after entering valid PIN."""
        # Incorrect PIN
        res = self.client.post('/judge/auth', data={'judge_pin': 'wrongpin'}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Incorrect code", res.get_data(as_text=True))
        self.assertEqual(self.client.get('/judge').status_code, 404)

        # Correct PIN
        res = self.client.post('/judge/auth', data={'judge_pin': 'bridge2026'}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        # Should now access judge console
        res_judge = self.client.get('/judge')
        self.assertEqual(res_judge.status_code, 200)
        self.assertIn("Academic Judge Console", res_judge.get_data(as_text=True))

if __name__ == '__main__':
    unittest.main()
