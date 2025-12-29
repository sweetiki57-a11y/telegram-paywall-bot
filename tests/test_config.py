"""
Tests for config module.
Run with: pytest tests/test_config.py -v
"""
import unittest
from src.core import config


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
    
    def test_get_admin_contact(self):
        """Test admin contact link generation."""
        link = config.get_admin_contact()
        if config.ADMIN_USERNAME:
            self.assertEqual(link, f'https://t.me/{config.ADMIN_USERNAME}')
        else:
            self.assertEqual(link, '')


if __name__ == '__main__':
    unittest.main(verbosity=2)

