"""
Tests for subscription service.
Run with: pytest tests/test_subscription.py -v
"""
import os
import unittest
from pathlib import Path
from datetime import datetime, timedelta

# Ensure JSON mode
os.environ['DATABASE_URL'] = ''

from src.core import config


class TestSubscriptionConfig(unittest.TestCase):
    """Tests for subscription configuration."""
    
    def test_subscription_plans_exist(self):
        """Test that subscription plans are configured."""
        self.assertIn('1_month', config.SUBSCRIPTION_PLANS)
        self.assertIn('3_months', config.SUBSCRIPTION_PLANS)
    
    def test_subscription_plan_structure(self):
        """Test subscription plan structure."""
        for plan_id, plan in config.SUBSCRIPTION_PLANS.items():
            self.assertIn('name', plan)
            self.assertIn('duration_days', plan)
            self.assertIn('price', plan)
            self.assertIn('currency', plan)
            
            self.assertIsInstance(plan['duration_days'], int)
            self.assertIsInstance(plan['price'], (int, float))
            self.assertGreater(plan['duration_days'], 0)
            self.assertGreater(plan['price'], 0)
    
    def test_1_month_plan(self):
        """Test 1 month plan configuration."""
        plan = config.SUBSCRIPTION_PLANS['1_month']
        self.assertEqual(plan['duration_days'], 30)
        self.assertEqual(plan['price'], 10.0)
    
    def test_3_months_plan(self):
        """Test 3 months plan configuration."""
        plan = config.SUBSCRIPTION_PLANS['3_months']
        self.assertEqual(plan['duration_days'], 90)
        self.assertEqual(plan['price'], 25.0)
    
    def test_get_plan_price(self):
        """Test get_plan_price function."""
        self.assertEqual(config.get_plan_price('1_month'), 10.0)
        self.assertEqual(config.get_plan_price('3_months'), 25.0)
        # Unknown plan should return default
        self.assertEqual(config.get_plan_price('unknown'), config.ACCESS_PRICE['amount'])


class TestAdminConfig(unittest.TestCase):
    """Tests for admin configuration."""
    
    def test_admin_id_set(self):
        """Test that admin ID is configured."""
        # Default should be set to BIG RUSSIAN BOSS
        self.assertEqual(config.ADMIN_ID, '998336047')


class TestCryptoWallets(unittest.TestCase):
    """Tests for crypto wallet configuration."""
    
    def test_no_card_payments(self):
        """Verify only crypto payments are configured (no cards)."""
        # Only crypto wallets should be configured
        self.assertIn('USDT_TRC20', config.CRYPTO_WALLETS)
        self.assertIn('ETH', config.CRYPTO_WALLETS)
        self.assertIn('BTC', config.CRYPTO_WALLETS)
        
        # No card-related keys
        self.assertNotIn('CARD', config.CRYPTO_WALLETS)
        self.assertNotIn('VISA', config.CRYPTO_WALLETS)
        self.assertNotIn('MASTERCARD', config.CRYPTO_WALLETS)
    
    def test_wallet_addresses_format(self):
        """Test wallet addresses have correct format."""
        # TRC20 starts with T
        usdt_address = config.CRYPTO_WALLETS['USDT_TRC20']['address']
        self.assertTrue(usdt_address.startswith('T'))
        
        # ETH starts with 0x
        eth_address = config.CRYPTO_WALLETS['ETH']['address']
        self.assertTrue(eth_address.startswith('0x'))
        
        # BTC starts with 1, 3, or bc1
        btc_address = config.CRYPTO_WALLETS['BTC']['address']
        self.assertTrue(
            btc_address.startswith('1') or 
            btc_address.startswith('3') or 
            btc_address.startswith('bc1')
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)

