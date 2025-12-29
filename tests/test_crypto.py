"""
Tests for crypto checker module.
Run with: pytest tests/test_crypto.py -v
"""
import os
import unittest
import asyncio
from pathlib import Path
from unittest.mock import patch

# Ensure JSON mode
os.environ['DATABASE_URL'] = ''

from src.services import payment
from src.services.crypto import checker as crypto_checker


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


if __name__ == '__main__':
    unittest.main(verbosity=2)

