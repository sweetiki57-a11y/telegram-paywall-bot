"""
Tests for bot module.
Run with: pytest tests/test_bot.py -v
"""
import os
import unittest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch

# Ensure JSON mode
os.environ['DATABASE_URL'] = ''

from src.core import config
from src.bot.texts import MESSAGES


class TestMessages(unittest.TestCase):
    """Tests for bot message templates."""
    
    def test_messages_dict_exists(self):
        """Test that MESSAGES dict exists and has required keys."""
        required_keys = [
            'welcome_access',
            'welcome_no_access',
            'help',
            'crypto_payment',
            'crypto_warning',
            'payment_confirmed',
            'network_error',
            'transaction_not_found',
            'invite_link_sent',
            'choose_plan',
            'subscription_info',
            'subscription_expired',
            'user_kicked'
        ]
        
        for key in required_keys:
            self.assertIn(key, MESSAGES)
    
    def test_messages_formatting(self):
        """Test that message templates can be formatted."""
        # Test crypto_payment formatting
        message = MESSAGES['crypto_payment'].format(
            plan_name='1 Month',
            amount=10.0
        )
        self.assertIn('1 Month', message)
        self.assertIn('10.00', message)
        
        # Test invite_link_sent formatting
        message = MESSAGES['invite_link_sent'].format(hours=24)
        self.assertIn('24', message)
    
    def test_subscription_messages(self):
        """Test subscription-related message templates."""
        # Test subscription_info
        message = MESSAGES['subscription_info'].format(
            plan_name='1 Month',
            expires_at='01.02.2025',
            days_left=30
        )
        self.assertIn('1 Month', message)
        self.assertIn('30', message)
        
        # Test subscription_expiring_soon
        message = MESSAGES['subscription_expiring_soon'].format(days=3)
        self.assertIn('3', message)


class TestOneTimeInvites(unittest.TestCase):
    """Tests for one-time invite link functionality."""
    
    def test_invite_link_hours_config(self):
        """Test invite link hours configuration."""
        self.assertIsInstance(config.INVITE_LINK_HOURS, int)
        self.assertGreater(config.INVITE_LINK_HOURS, 0)
    
    def test_create_one_time_invite_mock(self):
        """Test create_one_time_invite function with mocks."""
        from src.bot.handlers.callbacks import create_one_time_invite
        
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
        from src.bot.handlers.callbacks import create_one_time_invite
        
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


class TestBotHelpers(unittest.TestCase):
    """Tests for bot helper functions."""
    
    def test_get_admin_contact(self):
        """Test admin contact link generation."""
        with patch.object(config, 'ADMIN_USERNAME', 'testadmin'):
            link = config.get_admin_contact()
            self.assertEqual(link, 'https://t.me/testadmin')
    
    def test_get_admin_contact_empty(self):
        """Test admin contact link when no username."""
        with patch.object(config, 'ADMIN_USERNAME', ''):
            link = config.get_admin_contact()
            self.assertEqual(link, '')


class TestSubscriptionPlans(unittest.TestCase):
    """Tests for subscription plan configuration."""
    
    def test_plans_exist(self):
        """Test that subscription plans exist."""
        self.assertIn('1_month', config.SUBSCRIPTION_PLANS)
        self.assertIn('3_months', config.SUBSCRIPTION_PLANS)
    
    def test_plan_prices(self):
        """Test plan prices."""
        self.assertEqual(config.SUBSCRIPTION_PLANS['1_month']['price'], 10.0)
        self.assertEqual(config.SUBSCRIPTION_PLANS['3_months']['price'], 25.0)
    
    def test_plan_durations(self):
        """Test plan durations."""
        self.assertEqual(config.SUBSCRIPTION_PLANS['1_month']['duration_days'], 30)
        self.assertEqual(config.SUBSCRIPTION_PLANS['3_months']['duration_days'], 90)


if __name__ == '__main__':
    unittest.main(verbosity=2)
