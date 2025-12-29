"""
Comprehensive tests for Telegram Paywall Bot.
Run with: pytest test_bot.py -v --cov=. --cov-report=term-missing
"""
import os
import unittest
import asyncio
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timedelta

# Ensure we use JSON storage for tests (no database)
os.environ['DATABASE_URL'] = ''

import payment
import config
import crypto_checker


class TestPaymentModule(unittest.TestCase):
    """Tests for payment.py module (JSON mode)."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.payments_file = payment.PAYMENTS_FILE
        if self.payments_file.exists():
            self.payments_file.rename(self.payments_file.with_suffix('.json.bak'))
    
    def tearDown(self):
        """Clean up after tests."""
        if self.payments_file.exists():
            self.payments_file.unlink()
        backup_file = self.payments_file.with_suffix('.json.bak')
        if backup_file.exists():
            backup_file.rename(self.payments_file)
    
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
    
    def test_has_access_no_payment(self):
        """Test access check without payment."""
        self.assertFalse(payment.has_access(99999))
    
    def test_has_access_with_confirmed_payment(self):
        """Test access check with confirmed payment."""
        payment_id = payment.create_payment(12345, "test_user")
        payment.confirm_payment(payment_id)
        
        self.assertTrue(payment.has_access(12345))
    
    def test_has_access_with_pending_payment(self):
        """Test access check with pending payment."""
        payment.create_payment(12345, "test_user")
        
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
    
    def test_invite_link_functions_json_mode(self):
        """Test invite link functions in JSON mode (no DB)."""
        # These should not crash in JSON mode
        result = payment.save_invite_link("test", 123, "http://link", datetime.now())
        self.assertIsNone(result)  # Returns None in JSON mode
        
        result = payment.get_user_active_invite(123)
        self.assertIsNone(result)
        
        result = payment.mark_invite_used(1)
        self.assertFalse(result)
        
        stats = payment.get_invite_stats()
        self.assertEqual(stats['total'], 0)


class TestConfigModule(unittest.TestCase):
    """Tests for config.py module."""
    
    def test_access_price_structure(self):
        """Test access price configuration structure."""
        self.assertIn('amount', config.ACCESS_PRICE)
        self.assertIn('currency', config.ACCESS_PRICE)
        self.assertIsInstance(config.ACCESS_PRICE['amount'], (int, float))
        self.assertGreater(config.ACCESS_PRICE['amount'], 0)
    
    def test_crypto_wallets_structure(self):
        """Test crypto wallet configuration structure."""
        required_wallets = ['USDT_TRC20', 'ETH', 'BTC']
        
        for wallet in required_wallets:
            self.assertIn(wallet, config.CRYPTO_WALLETS)
            self.assertIn('address', config.CRYPTO_WALLETS[wallet])
            self.assertIn('network', config.CRYPTO_WALLETS[wallet])
            self.assertIn('description', config.CRYPTO_WALLETS[wallet])
    
    def test_wallet_address_formats(self):
        """Test wallet address formats."""
        # TRC20 addresses start with T
        usdt_address = config.CRYPTO_WALLETS['USDT_TRC20']['address']
        self.assertTrue(usdt_address.startswith('T'))
        
        # ETH addresses start with 0x
        eth_address = config.CRYPTO_WALLETS['ETH']['address']
        self.assertTrue(eth_address.startswith('0x'))
        
        # BTC addresses start with 1, 3, or bc1
        btc_address = config.CRYPTO_WALLETS['BTC']['address']
        self.assertTrue(
            btc_address.startswith('1') or 
            btc_address.startswith('3') or 
            btc_address.startswith('bc1')
        )


class TestCryptoCheckerModule(unittest.TestCase):
    """Tests for crypto_checker.py module."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        self.payments_file = payment.PAYMENTS_FILE
        if self.payments_file.exists():
            self.payments_file.rename(self.payments_file.with_suffix('.json.bak'))
    
    def tearDown(self):
        """Clean up after tests."""
        self.loop.close()
        
        if self.payments_file.exists():
            self.payments_file.unlink()
        backup_file = self.payments_file.with_suffix('.json.bak')
        if backup_file.exists():
            backup_file.rename(self.payments_file)
    
    def test_check_crypto_payment_found(self):
        """Test crypto payment check when found."""
        payment_data = {
            'payment_id': 'test123',
            'status': 'pending',
            'payment_method': 'crypto'
        }
        
        async def run_test():
            with patch.object(
                crypto_checker, 
                'check_tron_transaction',
                return_value={'found': True, 'network': 'TRC20', 'error': False}
            ):
                result = await crypto_checker.check_crypto_payment(payment_data)
                
                self.assertTrue(result.get('found'))
                self.assertFalse(result.get('network_error'))
        
        self.loop.run_until_complete(run_test())
    
    def test_check_crypto_payment_found_eth(self):
        """Test crypto payment check when found on ETH."""
        payment_data = {
            'payment_id': 'test123',
            'status': 'pending',
            'payment_method': 'crypto'
        }
        
        async def run_test():
            with patch.object(
                crypto_checker, 
                'check_tron_transaction',
                return_value={'found': False, 'error': False}
            ):
                with patch.object(
                    crypto_checker, 
                    'check_ethereum_transaction',
                    return_value={'found': True, 'network': 'ERC20', 'error': False}
                ):
                    result = await crypto_checker.check_crypto_payment(payment_data)
                    
                    self.assertTrue(result.get('found'))
                    self.assertEqual(result.get('network'), 'ERC20')
        
        self.loop.run_until_complete(run_test())
    
    def test_check_crypto_payment_found_btc(self):
        """Test crypto payment check when found on BTC."""
        payment_data = {
            'payment_id': 'test123',
            'status': 'pending',
            'payment_method': 'crypto'
        }
        
        async def run_test():
            with patch.object(
                crypto_checker, 
                'check_tron_transaction',
                return_value={'found': False, 'error': False}
            ):
                with patch.object(
                    crypto_checker, 
                    'check_ethereum_transaction',
                    return_value={'found': False, 'error': False}
                ):
                    with patch.object(
                        crypto_checker, 
                        'check_bitcoin_transaction',
                        return_value={'found': True, 'network': 'BTC', 'error': False}
                    ):
                        result = await crypto_checker.check_crypto_payment(payment_data)
                        
                        self.assertTrue(result.get('found'))
                        self.assertEqual(result.get('network'), 'BTC')
        
        self.loop.run_until_complete(run_test())
    
    def test_check_crypto_payment_not_pending(self):
        """Test crypto payment check for non-pending payment."""
        payment_data = {
            'payment_id': 'test123',
            'status': 'confirmed',
            'payment_method': 'crypto'
        }
        
        async def run_test():
            result = await crypto_checker.check_crypto_payment(payment_data)
            self.assertFalse(result.get('found'))
        
        self.loop.run_until_complete(run_test())
    
    def test_check_crypto_payment_all_networks_error(self):
        """Test crypto payment check when all networks fail."""
        payment_data = {
            'payment_id': 'test123',
            'status': 'pending',
            'payment_method': 'crypto'
        }
        
        async def run_test():
            error_result = {'found': False, 'error': True, 'message': 'API error'}
            
            with patch.object(crypto_checker, 'check_tron_transaction', return_value=error_result):
                with patch.object(crypto_checker, 'check_ethereum_transaction', return_value=error_result):
                    with patch.object(crypto_checker, 'check_bitcoin_transaction', return_value=error_result):
                        result = await crypto_checker.check_crypto_payment(payment_data)
                        
                        self.assertFalse(result.get('found'))
                        self.assertTrue(result.get('network_error'))
        
        self.loop.run_until_complete(run_test())
    
    def test_check_pending_payments(self):
        """Test checking all pending payments."""
        # Create test payments
        payment.create_payment(11111, "user1")
        payment.create_payment(22222, "user2")
        
        async def run_test():
            with patch.object(
                crypto_checker,
                'check_crypto_payment',
                return_value={'found': True, 'network': 'TRC20'}
            ):
                stats = await crypto_checker.check_pending_payments()
                
                self.assertEqual(stats['checked'], 2)
                self.assertEqual(stats['confirmed'], 2)
        
        self.loop.run_until_complete(run_test())
    
    def test_check_pending_payments_empty(self):
        """Test checking when no pending payments."""
        async def run_test():
            stats = await crypto_checker.check_pending_payments()
            
            self.assertEqual(stats['checked'], 0)
            self.assertEqual(stats['confirmed'], 0)
        
        self.loop.run_until_complete(run_test())


class TestBotHelpers(unittest.TestCase):
    """Tests for bot.py helper functions."""
    
    def test_get_admin_contact(self):
        """Test admin contact link generation."""
        from bot import get_admin_contact
        
        with patch.object(config, 'ADMIN_USERNAME', 'testadmin'):
            link = get_admin_contact()
            self.assertEqual(link, 'https://t.me/testadmin')
    
    def test_get_admin_contact_empty(self):
        """Test admin contact link when no username."""
        from bot import get_admin_contact
        
        with patch.object(config, 'ADMIN_USERNAME', ''):
            link = get_admin_contact()
            self.assertEqual(link, '')


class TestIntegration(unittest.TestCase):
    """Integration tests."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.payments_file = payment.PAYMENTS_FILE
        if self.payments_file.exists():
            self.payments_file.rename(self.payments_file.with_suffix('.json.bak'))
    
    def tearDown(self):
        """Clean up after tests."""
        if self.payments_file.exists():
            self.payments_file.unlink()
        backup_file = self.payments_file.with_suffix('.json.bak')
        if backup_file.exists():
            backup_file.rename(self.payments_file)
    
    def test_full_payment_flow(self):
        """Test complete payment flow."""
        # 1. Create payment
        payment_id = payment.create_payment(12345, "test_user")
        self.assertIsNotNone(payment_id)
        
        # 2. Check user doesn't have access yet
        self.assertFalse(payment.has_access(12345))
        
        # 3. Confirm payment
        result = payment.confirm_payment(payment_id)
        self.assertTrue(result)
        
        # 4. Check user now has access
        self.assertTrue(payment.has_access(12345))
        
        # 5. Mark as processed
        payment.mark_payment_processed(payment_id)
        
        # 6. Verify payment data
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
        
        # User should not have access
        self.assertFalse(payment.has_access(12345))
        
        # Check payment status
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['status'], 'rejected')


class TestMessages(unittest.TestCase):
    """Tests for bot message templates."""
    
    def test_messages_dict_exists(self):
        """Test that MESSAGES dict exists and has required keys."""
        from bot import MESSAGES
        
        required_keys = [
            'welcome_access',
            'welcome_no_access',
            'help',
            'crypto_payment',
            'crypto_warning',
            'payment_confirmed',
            'network_error',
            'transaction_not_found',
            'invite_link_sent'
        ]
        
        for key in required_keys:
            self.assertIn(key, MESSAGES)
    
    def test_messages_formatting(self):
        """Test that message templates can be formatted."""
        from bot import MESSAGES
        
        # Test welcome_no_access formatting
        message = MESSAGES['welcome_no_access'].format(
            amount=10.0,
            currency='USD'
        )
        self.assertIn('$10.00', message)
        self.assertIn('USD', message)
        
        # Test invite_link_sent formatting
        message = MESSAGES['invite_link_sent'].format(hours=24)
        self.assertIn('24', message)


class TestOneTimeInvites(unittest.TestCase):
    """Tests for one-time invite link functionality."""
    
    def test_invite_link_hours_config(self):
        """Test invite link hours configuration."""
        from bot import INVITE_LINK_HOURS
        self.assertIsInstance(INVITE_LINK_HOURS, int)
        self.assertGreater(INVITE_LINK_HOURS, 0)
    
    def test_create_one_time_invite_mock(self):
        """Test create_one_time_invite function with mocks."""
        from bot import create_one_time_invite
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def run_test():
            mock_context = MagicMock()
            mock_invite = MagicMock()
            mock_invite.invite_link = "https://t.me/+abc123"
            
            mock_context.bot.create_chat_invite_link = AsyncMock(return_value=mock_invite)
            
            with patch.object(config, 'PRIVATE_GROUP_ID', '-1001234567890'):
                result = await create_one_time_invite(mock_context, 12345, "payment123")
                
                self.assertEqual(result, "https://t.me/+abc123")
                mock_context.bot.create_chat_invite_link.assert_called_once()
        
        try:
            loop.run_until_complete(run_test())
        finally:
            loop.close()
    
    def test_create_one_time_invite_no_group_id(self):
        """Test create_one_time_invite with no group ID."""
        from bot import create_one_time_invite
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def run_test():
            mock_context = MagicMock()
            
            with patch.object(config, 'PRIVATE_GROUP_ID', ''):
                result = await create_one_time_invite(mock_context, 12345, "payment123")
                self.assertEqual(result, "")
        
        try:
            loop.run_until_complete(run_test())
        finally:
            loop.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
