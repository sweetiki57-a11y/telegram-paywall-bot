"""
Unit tests for Telegram Payment Bot.
"""
import unittest
from pathlib import Path

import payment
import config


class TestPaymentSystem(unittest.TestCase):
    """Tests for payment system."""
    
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
        payment_id = payment.create_payment(12345, "test_user", "crypto")
        self.assertIsNotNone(payment_id)
        self.assertEqual(len(payment_id), 12)
        
        payment_data = payment.get_payment(payment_id)
        self.assertIsNotNone(payment_data)
        self.assertEqual(payment_data['user_id'], 12345)
        self.assertEqual(payment_data['username'], "test_user")
        self.assertEqual(payment_data['payment_method'], "crypto")
        self.assertEqual(payment_data['status'], "pending")
    
    def test_confirm_payment(self):
        """Test payment confirmation."""
        payment_id = payment.create_payment(12345, "test_user", "card")
        self.assertTrue(payment.confirm_payment(payment_id))
        
        payment_data = payment.get_payment(payment_id)
        self.assertEqual(payment_data['status'], "confirmed")
        self.assertIsNotNone(payment_data['confirmed_at'])
    
    def test_has_access(self):
        """Test access checking."""
        # User without access
        self.assertFalse(payment.has_access(99999))
        
        # Create and confirm payment
        payment_id = payment.create_payment(12345, "test_user", "crypto")
        payment.confirm_payment(payment_id)
        
        # User should have access
        self.assertTrue(payment.has_access(12345))
    
    def test_get_user_payment(self):
        """Test getting user payment."""
        payment_id = payment.create_payment(12345, "test_user", "crypto")
        payment.confirm_payment(payment_id)
        
        user_payment = payment.get_user_payment(12345)
        self.assertIsNotNone(user_payment)
        self.assertEqual(user_payment['user_id'], 12345)
        self.assertEqual(user_payment['status'], "confirmed")


class TestConfig(unittest.TestCase):
    """Tests for configuration."""
    
    def test_access_price(self):
        """Test access price configuration."""
        self.assertIn('amount', config.ACCESS_PRICE)
        self.assertIn('currency', config.ACCESS_PRICE)
        self.assertIsInstance(config.ACCESS_PRICE['amount'], (int, float))
        self.assertGreater(config.ACCESS_PRICE['amount'], 0)
    
    def test_crypto_wallets(self):
        """Test crypto wallet configuration."""
        self.assertIn('USDT_TRC20', config.CRYPTO_WALLETS)
        self.assertIn('ETH', config.CRYPTO_WALLETS)
        self.assertIn('BTC', config.CRYPTO_WALLETS)
        
        for wallet_key, wallet_data in config.CRYPTO_WALLETS.items():
            self.assertIn('address', wallet_data)
            self.assertIn('network', wallet_data)
            self.assertIn('description', wallet_data)
            self.assertIsInstance(wallet_data['address'], str)
            self.assertGreater(len(wallet_data['address']), 0)
    
    def test_wallet_addresses(self):
        """Test wallet address formats."""
        # USDT TRC20 should start with T
        usdt_address = config.CRYPTO_WALLETS['USDT_TRC20']['address']
        self.assertTrue(usdt_address.startswith('T'))
        
        # ETH should start with 0x
        eth_address = config.CRYPTO_WALLETS['ETH']['address']
        self.assertTrue(eth_address.startswith('0x'))
        
        # BTC should start with 1 or bc1
        btc_address = config.CRYPTO_WALLETS['BTC']['address']
        self.assertTrue(
            btc_address.startswith('1') or btc_address.startswith('bc1')
        )


if __name__ == '__main__':
    print("🧪 Running Telegram Payment Bot Tests\n")
    print("=" * 50)
    unittest.main(verbosity=2)
