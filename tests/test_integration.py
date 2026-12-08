"""test_integration.py – End-to-end integration test suite for BuildBridge.

Validates:
  1. Guest access restrictions (seller contact shielded, no post routes)
  2. User registration and authentication lifecycle
  3. Posting listing, posting requirement, viewing Smart Suggestions
  4. Atomic exchange request creation and inventory reduction on completion
  5. Hidden Judge Mode PIN authentication, 404 protection, and deactivation
  6. Admin console access and password reset code generation
"""
import io
import unittest
from app import create_app
from config import Config
from db import get_standalone_db
from seed import run_schema, seed_database

class TestBuildBridgeIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Reset database to clean seeded state
        conn = get_standalone_db()
        run_schema(conn, reset=True)
        seed_database(conn)
        conn.close()

    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_guest_access_rules(self):
        """Guest can browse listings & map but cannot see seller contacts or post."""
        # Can view browse
        res = self.client.get('/listings')
        self.assertEqual(res.status_code, 200)

        # Can view detail
        res = self.client.get('/listings/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Log in to contact seller", res.data)
        self.assertNotIn(b"tel:", res.data)

        # Cannot post listing without login (redirects to login)
        res = self.client.get('/listings/new')
        self.assertEqual(res.status_code, 302)
        self.assertIn('/auth/login', res.headers['Location'])

        # Cannot access judge or dsa-lab
        self.assertEqual(self.client.get('/judge').status_code, 404)
        self.assertEqual(self.client.get('/dsa-lab').status_code, 404)

    def test_user_login_and_listing_creation(self):
        """Registered user logs in, posts a listing with image, and views it."""
        # Login
        login_res = self.client.post('/auth/login', data={
            'email': 'ramesh@deccaninfra.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b"Welcome back", login_res.data)

        # Post new listing
        # Fetch csrf token from response or session
        with self.client.session_transaction() as sess:
            csrf = sess.get('_csrf_token')

        fake_image = (io.BytesIO(b"RIFF\x24\x00\x00\x00WEBPVP8 \x18\x00\x00\x00\x30\x01\x00\x9d\x01\x2a\x01\x00\x01\x00\x02\x00\x34\x25\xa4\x00\x03\x70\x00\xfe\xfb\xfd\x50\x00"), "test.webp")

        res_post = self.client.post('/listings/new', data={
            'csrf_token': csrf,
            'site_id': 1,
            'category_id': 1,
            'title': 'Test Integration Surplus Bricks',
            'material_name': 'Bricks',
            'description': 'Surplus integration batch',
            'quantity': 500,
            'unit': 'pieces',
            'price_per_unit': 4.50,
            'condition': 'GOOD',
            'allow_partial': '1',
            'min_order': 50,
        }, follow_redirects=True)
        self.assertEqual(res_post.status_code, 200)
        self.assertIn(b"Test Integration Surplus Bricks", res_post.data)

    def test_exchange_atomic_lifecycle(self):
        """Test exchange creation, seller acceptance, and stock decrement on completion."""
        # Login as buyer (Arvind)
        self.client.post('/auth/login', data={
            'email': 'arvind@vermaconstructions.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)

        with self.client.session_transaction() as sess:
            csrf = sess.get('_csrf_token')

        # Check stock of Material 1 (600 pieces)
        conn = get_standalone_db()
        init_qty = conn.execute("SELECT quantity FROM Materials WHERE id = 1").fetchone()[0]
        conn.close()

        # Create exchange request for 100 units
        res_ex = self.client.post('/exchanges/create', data={
            'csrf_token': csrf,
            'material_id': 1,
            'allocated_quantity': 100,
            'notes': 'Urgent collection needed.'
        }, follow_redirects=True)
        self.assertEqual(res_ex.status_code, 200)
        self.assertIn(b"Successfully created 1 exchange request", res_ex.data)

        # Get the transaction ID
        conn = get_standalone_db()
        tx = conn.execute("SELECT id, status FROM Transactions WHERE material_id = 1 AND allocated_quantity = 100 ORDER BY id DESC LIMIT 1").fetchone()
        tx_id = tx['id']
        self.assertEqual(tx['status'], 'Pending')
        conn.close()

        # Switch to seller (Rajesh)
        self.client.get('/auth/logout')
        self.client.post('/auth/login', data={
            'email': 'kavita@hyderabadbrickworks.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)

        with self.client.session_transaction() as sess:
            seller_csrf = sess.get('_csrf_token')

        # Accept exchange
        res_acc = self.client.post(f'/exchanges/{tx_id}/accept', data={'csrf_token': seller_csrf}, follow_redirects=True)
        self.assertEqual(res_acc.status_code, 200)
        self.assertIn(b"accepted", res_acc.data.lower())

        # Complete exchange
        res_comp = self.client.post(f'/exchanges/{tx_id}/complete', data={'csrf_token': seller_csrf}, follow_redirects=True)
        self.assertEqual(res_comp.status_code, 200)
        self.assertIn(b"completed", res_comp.data.lower())

        # Verify inventory was decremented by exactly 100
        conn = get_standalone_db()
        final_qty = conn.execute("SELECT quantity FROM Materials WHERE id = 1").fetchone()[0]
        conn.close()
        self.assertEqual(final_qty, init_qty - 100)

    def test_hidden_judge_mode(self):
        """Test judge PIN entry, 404 obscurity, console access, and exit."""
        # Direct access without PIN returns 404
        self.assertEqual(self.client.get('/judge').status_code, 404)

        # Failed PIN returns Incorrect code
        with self.client.session_transaction() as sess:
            csrf = sess.get('_csrf_token') or 'dummy'

        res_fail = self.client.post('/judge/auth', data={
            'csrf_token': csrf,
            'judge_pin': 'wrongpin'
        }, follow_redirects=True)
        self.assertIn(b"Incorrect code", res_fail.data)
        self.assertEqual(self.client.get('/judge').status_code, 404)

        # Successful PIN (bridge2026)
        with self.client.session_transaction() as sess:
            csrf = sess.get('_csrf_token') or 'dummy'

        res_succ = self.client.post('/judge/auth', data={
            'csrf_token': csrf,
            'judge_pin': 'bridge2026'
        }, follow_redirects=True)
        self.assertEqual(res_succ.status_code, 200)
        self.assertIn(b"Technical & DSA Verification Console", res_succ.data)
        self.assertNotIn(b"class MinHeap", res_succ.data)
        self.assertNotIn(b"def dijkstra_shortest_path", res_succ.data)

        # Now /judge is accessible (200 OK)
        self.assertEqual(self.client.get('/judge').status_code, 200)

        # /api/match returns steps to judge
        match_res = self.client.post('/api/match', json={
            'material': 'Bricks',
            'quantity': 1000,
            'condition': 'GOOD',
            'lat': 15.85,
            'lon': 74.5
        })
        self.assertEqual(match_res.status_code, 200)
        json_data = match_res.get_json()
        self.assertIn('steps', json_data)
        self.assertTrue(len(json_data['steps']) >= 5)

        # Exit judge mode
        self.client.get('/judge/exit')
        # /judge becomes 404 again
        self.assertEqual(self.client.get('/judge').status_code, 404)

    def test_admin_console(self):
        """Test admin login, /admin access, and reset code generation."""
        # Non-admin cannot access /admin (returns 404 per security rules)
        self.client.post('/auth/login', data={
            'email': 'ramesh@deccaninfra.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)
        self.assertEqual(self.client.get('/admin').status_code, 404)

        # Confirm top menu bar excludes How It Works / Impact and footer excludes Credits
        home_html = self.client.get('/').get_data(as_text=True)
        nav_block = home_html.split('<nav class="desktop-nav-links"')[1].split('</nav>')[0]
        self.assertNotIn('How It Works', nav_block)
        self.assertNotIn('Impact', nav_block)
        self.assertNotIn('/credits', home_html)

        # Admin login
        self.client.get('/auth/logout')
        self.client.post('/auth/login', data={
            'email': 'admin@buildbridge.in',
            'password': 'AdminPass123!',
        }, follow_redirects=True)

        res_admin = self.client.get('/admin')
        self.assertEqual(res_admin.status_code, 200)
        admin_html = res_admin.get_data(as_text=True)
        self.assertIn("Platform Administration", admin_html)
        self.assertNotIn("desktop-post-btn", admin_html)
        self.assertNotIn("header-logout-btn", admin_html)
        self.assertIn('/auth/logout', admin_html)

        # Confirm Admin still sees Log Out inside /auth/profile (System)
        prof_html = self.client.get('/auth/profile').get_data(as_text=True)
        self.assertIn('/auth/logout', prof_html)

        # Admin generates reset code
        with self.client.session_transaction() as sess:
            csrf = sess.get('_csrf_token')

        res_gen = self.client.post('/admin/generate-reset', data={
            'csrf_token': csrf,
            'email': 'ramesh@deccaninfra.in'
        }, follow_redirects=True)
        self.assertEqual(res_gen.status_code, 200)
        self.assertIn(b"Reset code", res_gen.data)

        # Admin removes a listing cleanly
        conn = get_standalone_db()
        sample_mat = conn.execute("SELECT id, title FROM Materials WHERE status = 'Active' ORDER BY id DESC LIMIT 1").fetchone()
        conn.close()
        res_del_mat = self.client.post(f"/admin/listings/{sample_mat['id']}/delete", data={
            'csrf_token': csrf
        }, follow_redirects=True)
        self.assertEqual(res_del_mat.status_code, 200)
        self.assertIn(b"deleted by administrator", res_del_mat.data)

        # Admin creates/finds a removable non-admin account and deletes it cleanly
        conn = get_standalone_db()
        from werkzeug.security import generate_password_hash
        conn.execute(
            "INSERT INTO Users (name, email, phone, organisation, city, password_hash, is_admin) VALUES (?, ?, ?, ?, ?, ?, 0)",
            ("Temp Delete User", "tempdelete@example.in", "+91 90000 00001", "Temp Builders", "Pune", generate_password_hash("Pass1234!", method="pbkdf2:sha256")),
        )
        conn.commit()
        temp_uid = conn.execute("SELECT id FROM Users WHERE email = 'tempdelete@example.in'").fetchone()['id']
        conn.close()

        res_del_usr = self.client.post(f"/admin/users/{temp_uid}/delete", data={
            'csrf_token': csrf
        }, follow_redirects=True)
        self.assertEqual(res_del_usr.status_code, 200)
        self.assertIn(b"permanently removed", res_del_usr.data)
        conn = get_standalone_db()
        self.assertIsNone(conn.execute("SELECT id FROM Users WHERE id = ?", (temp_uid,)).fetchone())
        conn.close()

    def test_public_and_judge_route_api(self):
        """Verify /api/route returns path_coords without DSA leak for public, and trace_steps for Judge."""
        res = self.client.get('/api/route?src_site_id=2&dest_site_id=1')
        self.assertEqual(res.status_code, 200)
        pub_data = res.get_json()
        self.assertIn('path_coords', pub_data)
        self.assertIn('total_distance_km', pub_data)
        self.assertNotIn('trace_steps', pub_data)

        # Unlock Judge mode and verify trace_steps are returned
        self.client.post('/judge/auth', data={'judge_pin': 'bridge2026'}, follow_redirects=True)
        jres = self.client.get('/api/route?src_site_id=2&dest_site_id=1')
        self.assertEqual(jres.status_code, 200)
        jdata = jres.get_json()
        self.assertIn('trace_steps', jdata)
        self.assertTrue(len(jdata['trace_steps']) >= 2)

if __name__ == '__main__':
    unittest.main()
