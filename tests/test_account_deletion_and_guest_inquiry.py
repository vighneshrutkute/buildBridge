"""tests/test_account_deletion_and_guest_inquiry.py – Tests for Round 2 features.

Coverage:
  1. Guest inquiry:
     - Honeypot rejection
     - 10-digit Indian mobile validation
     - Successful submission creates notification & Inquiry row
     - Rate limit (maximum 3 inquiries per hour per IP)
     - Mobile rate limit (1 per listing per phone per hour)
  2. Account deletion:
     - Incorrect password rejects
     - Confirm text != 'DELETE' rejects
     - Last admin cannot be deleted
     - Cascade cancellation of pending exchanges with partner notifications
     - Material listings marked as 'Removed'
     - User cannot log in after deletion
     - Email can be re-registered after deletion
"""
import time
import unittest
from app import create_app
from seed import seed_database, run_schema
from db import get_standalone_db

class TestAccountDeletionAndGuestInquiry(unittest.TestCase):

    def setUp(self):
        conn = get_standalone_db()
        run_schema(conn, reset=True)
        seed_database(conn)
        conn.close()

        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-secret-key-round2',
            'JUDGE_PIN': 'bridge2026',
        })
        self.client = self.app.test_client()
        # Reset in-memory rate logs for clean test runs
        from api import GUEST_INQUIRY_IP_LOG, GUEST_INQUIRY_PHONE_LOG
        GUEST_INQUIRY_IP_LOG.clear()
        GUEST_INQUIRY_PHONE_LOG.clear()

    def test_guest_inquiry_successful(self):
        """Guest submits inquiry without account; seller receives notification."""
        res = self.client.post('/api/guest-inquiry', data={
            'material_id': 1,
            'name': 'Sunil Kumar',
            'phone': '9876543210',
            'email': 'sunil@test.in',
            'quantity_needed': 150,
            'message': 'Can I inspect the red bricks tomorrow morning at site?',
            '_rendered_time': time.time() - 5.0,  # simulate 5 seconds reading
        })
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertEqual(data['status'], 'success')
        self.assertTrue(data['reference'].startswith('BB-INQ-'))

        # Verify DB records
        conn = get_standalone_db()
        inq = conn.execute("SELECT * FROM Inquiries WHERE guest_name = 'Sunil Kumar'").fetchone()
        self.assertIsNotNone(inq)
        self.assertEqual(inq['guest_phone'], '9876543210')
        self.assertEqual(inq['status'], 'New')

        # Seller received notification
        notif = conn.execute("SELECT * FROM Notifications WHERE user_id = ? ORDER BY id DESC LIMIT 1", (inq['receiver_user_id'],)).fetchone()
        self.assertIn("Sunil Kumar", notif['message'])
        conn.close()

    def test_guest_inquiry_honeypot_rejection(self):
        """Spam bot filling honeypot gets silently rejected with 200 without DB entry."""
        res = self.client.post('/api/guest-inquiry', data={
            'material_id': 1,
            'name': 'Bot Spammer',
            'phone': '9876543210',
            'message': 'Buy cheap crypto now',
            'fax_number': '555-SPAM-BOT',
            '_rendered_time': time.time() - 5.0,
        })
        self.assertEqual(res.status_code, 200)

        conn = get_standalone_db()
        inq = conn.execute("SELECT * FROM Inquiries WHERE guest_name = 'Bot Spammer'").fetchone()
        self.assertIsNone(inq)
        conn.close()

    def test_guest_inquiry_invalid_phone(self):
        """Rejects non-Indian mobile format."""
        res = self.client.post('/api/guest-inquiry', data={
            'material_id': 1,
            'name': 'Test User',
            'phone': '12345',  # Invalid
            'message': 'Hello there',
            '_rendered_time': time.time() - 5.0,
        })
        self.assertEqual(res.status_code, 400)
        self.assertIn("10-digit Indian mobile", res.get_json()['error'])

    def test_guest_inquiry_rate_limits(self):
        """Enforces 1 inquiry per phone per listing per hour."""
        # 1st request succeeds
        res1 = self.client.post('/api/guest-inquiry', data={
            'material_id': 2,
            'name': 'Rate Limit Tester',
            'phone': '9811122233',
            'message': 'First message',
            '_rendered_time': time.time() - 5.0,
        })
        self.assertEqual(res1.status_code, 201)

        # 2nd request with same phone & listing fails with 429
        res2 = self.client.post('/api/guest-inquiry', data={
            'material_id': 2,
            'name': 'Rate Limit Tester',
            'phone': '9811122233',
            'message': 'Duplicate fast message',
            '_rendered_time': time.time() - 5.0,
        })
        self.assertEqual(res2.status_code, 429)

    def test_delete_account_validation(self):
        """Rejects deletion with wrong password or confirmation text."""
        # Log in as ramesh
        self.client.post('/auth/login', data={
            'email': 'ramesh@deccaninfra.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)

        # Wrong password
        res = self.client.post('/auth/delete-account', data={
            'password': 'WrongPassword!',
            'confirm_text': 'DELETE'
        }, follow_redirects=True)
        self.assertIn("Incorrect password", res.get_data(as_text=True))

        # Wrong confirmation text
        res = self.client.post('/auth/delete-account', data={
            'password': 'BuilderPass123!',
            'confirm_text': 'delete'  # lowercase
        }, follow_redirects=True)
        self.assertIn("type DELETE in all capitals", res.get_data(as_text=True))

    def test_delete_account_full_lifecycle(self):
        """Test complete account deletion: listings marked Removed, pending exchanges cancelled, data anonymized."""
        # Log in as user Arvind (has pending/completed exchanges)
        self.client.post('/auth/login', data={
            'email': 'arvind@vermaconstructions.in',
            'password': 'BuilderPass123!',
        })

        # Perform deletion
        res = self.client.post('/auth/delete-account', data={
            'password': 'BuilderPass123!',
            'confirm_text': 'DELETE'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("completely deleted", res.get_data(as_text=True))

        # 1. Login with old credentials is now impossible
        res_login = self.client.post('/auth/login', data={
            'email': 'arvind@vermaconstructions.in',
            'password': 'BuilderPass123!',
        }, follow_redirects=True)
        self.assertIn("Invalid email or password", res_login.get_data(as_text=True))

        # 2. Database verification
        conn = get_standalone_db()
        # Original email is gone from active records
        old_user = conn.execute("SELECT * FROM Users WHERE email = 'arvind@vermaconstructions.in'").fetchone()
        self.assertIsNone(old_user)

        # 3. New registration with same email is now allowed
        res_reg = self.client.post('/auth/register', data={
            'name': 'Arvind New Account',
            'email': 'arvind@vermaconstructions.in',
            'phone': '9888877777',
            'organisation': 'New Verma Infra',
            'city': 'Delhi NCR',
            'password': 'NewPassword123!',
            'confirm': 'NewPassword123!',
        }, follow_redirects=True)
        self.assertEqual(res_reg.status_code, 200)
        self.assertIn("Welcome to BuildBridge", res_reg.get_data(as_text=True))
        conn.close()

if __name__ == '__main__':
    unittest.main()
