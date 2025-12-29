"""
Tests for payment service.
Run with: pytest tests/test_payment.py -v
"""
import os
import json
import unittest
from pathlib import Path
from datetime import datetime, timedelta

# Ensure JSON mode
os.environ['DATABASE_URL'] = ''

from src.services import payment
from src.core import config


class TestPaymentModule(unittest.TestCase):
    """Tests for payment.py module (JSON mode)."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.payments_file = payment.PAYMENTS_FILE
        self.subscriptions_file = payment.SUBSCRIPTIONS_FILE
        
        if self.payments_file.exists():
            self.payments_file.rename(self.payments_file.with_suffix('.json.bak'))
        if self.subscriptions_file.exists():
            self.subscriptions_file.rename(self.subscriptions_file.with_suffix('.json.sub.bak'))
    
    def tearDown(self):
        """Clean up after tests."""
        if self.payments_file.exists():
            self.payments_file.unlink()
        if self.subscriptions_file.exists():
            self.subscriptions_file.unlink()
            
        backup_file = self.payments_file.with_suffix('.json.bak')
        if backup_file.exists():
            backup_file.rename(self.payments_file)
        sub_backup = self.subscriptions_file.with_suffix('.json.sub.bak')
        if sub_backup.exists():
            sub_backup.rename(self.subscriptions_file)
    
    def _create_subscription(self, user_id: int, is_active: bool = True, days_left: int = 30):
        """Helper to create a subscription in JSON mode."""
        subs = {}
        if self.subscriptions_file.exists():
            with open(self.subscriptions_file, 'r') as f:
                subs = json.load(f)
        
        expires_at = datetime.now() + timedelta(days=days_left)
        subs[str(user_id)] = {
            'user_id': user_id,
            'plan_id': '1_month',
            'is_active': is_active,
            'expires_at': expires_at.isoformat()
        }
        
        with open(self.subscriptions_file, 'w') as f:
            json.dump(subs, f)
    
    def test_create_payment(self):
        """Test payment creation."""
        payment_id = payment.create_payment(12345, "test_user")
        
        self.assertIsNotNone(payment_id)
        self.assertEqual(len(payment_id), 12)
        
        payment_data = payment.get_payment(payment_id)
        self.assertIsNotNone(payment_data)
        self.assertEqual(payment_data['user_id'], 12345)
        self.assertEqual(payment_data['username'], "test_user")
        self.assertEqual(payment_data['status'], "pending")
    
    def test_create_payment_with_plan(self):
        """Test payment creation with specific plan."""
        payment_id = payment.create_payment(12345, "test_user", "3_months")
        
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['plan_id'], "3_months")
        self.assertEqual(payment_data['amount'], 25.0)
    
    def test_confirm_payment(self):
        """Test payment confirmation."""
        payment_id = payment.create_payment(12345, "test_user")
        
        result = payment.confirm_payment(payment_id)
        self.assertTrue(result)
        
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['status'], "confirmed")
        self.assertIsNotNone(payment_data['confirmed_at'])
    
    def test_confirm_nonexistent_payment(self):
        """Test confirming non-existent payment."""
        result = payment.confirm_payment("nonexistent123")
        self.assertFalse(result)
    
    def test_reject_payment(self):
        """Test payment rejection."""
        payment_id = payment.create_payment(12345, "test_user")
        
        result = payment.reject_payment(payment_id)
        self.assertTrue(result)
        
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['status'], "rejected")
    
    def test_reject_nonexistent_payment(self):
        """Test rejecting non-existent payment."""
        result = payment.reject_payment("nonexistent123")
        self.assertFalse(result)
    
    def test_has_access_no_subscription(self):
        """Test access check without subscription."""
        self.assertFalse(payment.has_access(99999))
    
    def test_has_access_with_active_subscription(self):
        """Test access check with active subscription."""
        self._create_subscription(12345, is_active=True, days_left=30)
        self.assertTrue(payment.has_access(12345))
    
    def test_has_access_with_expired_subscription(self):
        """Test access check with expired subscription."""
        self._create_subscription(12345, is_active=True, days_left=-1)
        self.assertFalse(payment.has_access(12345))
    
    def test_has_access_with_inactive_subscription(self):
        """Test access check with inactive subscription."""
        self._create_subscription(12345, is_active=False, days_left=30)
        self.assertFalse(payment.has_access(12345))
    
    def test_get_user_payment(self):
        """Test getting user's payment."""
        payment_id = payment.create_payment(12345, "test_user")
        payment.confirm_payment(payment_id)
        
        user_payment = payment.get_user_payment(12345)
        self.assertIsNotNone(user_payment)
        self.assertEqual(user_payment['user_id'], 12345)
        self.assertEqual(user_payment['status'], "confirmed")
    
    def test_get_pending_payments(self):
        """Test getting pending payments."""
        payment.create_payment(11111, "user1")
        payment.create_payment(22222, "user2")
        payment_id3 = payment.create_payment(33333, "user3")
        payment.confirm_payment(payment_id3)
        
        pending = payment.get_pending_payments()
        self.assertEqual(len(pending), 2)
    
    def test_get_payment_stats(self):
        """Test payment statistics."""
        payment.create_payment(11111, "user1")  # pending
        
        payment_id2 = payment.create_payment(22222, "user2")
        payment.confirm_payment(payment_id2)  # confirmed
        
        payment_id3 = payment.create_payment(33333, "user3")
        payment.reject_payment(payment_id3)  # rejected
        
        stats = payment.get_payment_stats()
        self.assertEqual(stats['total'], 3)
        self.assertEqual(stats['pending'], 1)
        self.assertEqual(stats['confirmed'], 1)
        self.assertEqual(stats['rejected'], 1)
    
    def test_mark_payment_processed(self):
        """Test marking payment as processed."""
        payment_id = payment.create_payment(12345, "test_user")
        
        result = payment.mark_payment_processed(payment_id)
        self.assertTrue(result)
        
        payment_data = payment.get_payment(payment_id)
        self.assertTrue(payment_data.get('processed', False))
    
    def test_get_unprocessed_confirmed_payments(self):
        """Test getting unprocessed confirmed payments."""
        # Create and confirm payment
        payment_id = payment.create_payment(12345, "test_user")
        payment.confirm_payment(payment_id)
        
        # Should be in unprocessed list
        unprocessed = payment.get_unprocessed_confirmed_payments()
        self.assertEqual(len(unprocessed), 1)
        
        # Mark as processed
        payment.mark_payment_processed(payment_id)
        
        # Should not be in unprocessed list anymore
        unprocessed = payment.get_unprocessed_confirmed_payments()
        self.assertEqual(len(unprocessed), 0)


class TestIntegration(unittest.TestCase):
    """Integration tests."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.payments_file = payment.PAYMENTS_FILE
        self.subscriptions_file = payment.SUBSCRIPTIONS_FILE
        
        if self.payments_file.exists():
            self.payments_file.rename(self.payments_file.with_suffix('.json.bak'))
        if self.subscriptions_file.exists():
            self.subscriptions_file.rename(self.subscriptions_file.with_suffix('.json.sub.bak'))
    
    def tearDown(self):
        """Clean up after tests."""
        if self.payments_file.exists():
            self.payments_file.unlink()
        if self.subscriptions_file.exists():
            self.subscriptions_file.unlink()
            
        backup_file = self.payments_file.with_suffix('.json.bak')
        if backup_file.exists():
            backup_file.rename(self.payments_file)
        sub_backup = self.subscriptions_file.with_suffix('.json.sub.bak')
        if sub_backup.exists():
            sub_backup.rename(self.subscriptions_file)
    
    def _create_subscription(self, user_id: int, is_active: bool = True, days_left: int = 30):
        """Helper to create a subscription in JSON mode."""
        subs = {}
        if self.subscriptions_file.exists():
            with open(self.subscriptions_file, 'r') as f:
                subs = json.load(f)
        
        expires_at = datetime.now() + timedelta(days=days_left)
        subs[str(user_id)] = {
            'user_id': user_id,
            'plan_id': '1_month',
            'is_active': is_active,
            'expires_at': expires_at.isoformat()
        }
        
        with open(self.subscriptions_file, 'w') as f:
            json.dump(subs, f)
    
    def test_full_payment_flow(self):
        """Test complete payment flow."""
        # 1. Create payment
        payment_id = payment.create_payment(12345, "test_user")
        self.assertIsNotNone(payment_id)
        
        # 2. Check user doesn't have access yet (no subscription)
        self.assertFalse(payment.has_access(12345))
        
        # 3. Confirm payment
        result = payment.confirm_payment(payment_id)
        self.assertTrue(result)
        
        # 4. Create subscription (normally done by callback handler)
        self._create_subscription(12345, is_active=True, days_left=30)
        
        # 5. Check user now has access
        self.assertTrue(payment.has_access(12345))
        
        # 6. Mark as processed
        payment.mark_payment_processed(payment_id)
        
        # 7. Verify payment data
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['status'], 'confirmed')
        self.assertTrue(payment_data.get('processed', False))
    
    def test_multiple_users_flow(self):
        """Test multiple users payment flow."""
        users = [
            (11111, "user1"),
            (22222, "user2"),
            (33333, "user3"),
        ]
        
        payment_ids = []
        
        # Create payments for all users
        for user_id, username in users:
            payment_id = payment.create_payment(user_id, username)
            payment_ids.append(payment_id)
        
        # Confirm only first two
        payment.confirm_payment(payment_ids[0])
        payment.confirm_payment(payment_ids[1])
        
        # Create subscriptions for confirmed
        self._create_subscription(11111, is_active=True, days_left=30)
        self._create_subscription(22222, is_active=True, days_left=30)
        
        # Check access
        self.assertTrue(payment.has_access(11111))
        self.assertTrue(payment.has_access(22222))
        self.assertFalse(payment.has_access(33333))
        
        # Check stats
        stats = payment.get_payment_stats()
        self.assertEqual(stats['total'], 3)
        self.assertEqual(stats['confirmed'], 2)
        self.assertEqual(stats['pending'], 1)
    
    def test_payment_rejection_flow(self):
        """Test payment rejection flow."""
        payment_id = payment.create_payment(12345, "test_user")
        
        # Reject payment
        result = payment.reject_payment(payment_id)
        self.assertTrue(result)
        
        # User should not have access (no subscription)
        self.assertFalse(payment.has_access(12345))
        
        # Check payment status
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['status'], 'rejected')


if __name__ == '__main__':
    unittest.main(verbosity=2)
