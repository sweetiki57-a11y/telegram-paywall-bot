"""
Bot configuration settings.
All sensitive data is loaded from environment variables.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Bot token
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Admin configuration
ADMIN_ID = os.getenv('ADMIN_ID', '998336047')  # BIG RUSSIAN BOSS
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')

# Subscription plans (prices in USD)
SUBSCRIPTION_PLANS = {
    '1_month': {
        'name': '1 Month',
        'duration_days': 30,
        'price': 10.0,
        'currency': 'USD'
    },
    '3_months': {
        'name': '3 Months',
        'duration_days': 90,
        'price': 25.0,
        'currency': 'USD'
    }
}

# Default plan for backward compatibility
ACCESS_PRICE = {
    'amount': 10.0,
    'currency': 'USD'
}

# Crypto wallet configurations (NO CARDS - crypto only!)
CRYPTO_WALLETS = {
    'USDT_TRC20': {
        'address': os.getenv('USDT_TRC20_WALLET', 'TYwoGrDAoVRZFjmkV65R1Nzw4zi75Ta4sw'),
        'network': 'TRC20 (TRON)',
        'description': 'USDT TRC20 - ONLY for USDT on TRC20 network'
    },
    'ETH': {
        'address': os.getenv('ETH_WALLET', '0xe5ba8289f6257edae3af3391a8d3f4ac79f999a1'),
        'network': 'ERC20 (Ethereum)',
        'description': 'ETH / USDT ERC20 - for ETH and any Ethereum tokens'
    },
    'BTC': {
        'address': os.getenv('BTC_WALLET', '1GXhzcufWfjHNGdKnjfYXn1nNV8hhc6ejs'),
        'network': 'Bitcoin (BTC)',
        'description': 'BTC - ONLY for Bitcoin'
    }
}

# Private group ID (can be obtained via @userinfobot)
PRIVATE_GROUP_ID = os.getenv('PRIVATE_GROUP_ID', '')

# Database URL (provided by Heroku automatically)
DATABASE_URL = os.getenv('DATABASE_URL', '')

# Fix for Heroku's postgres:// vs postgresql://
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

# Invite link settings
INVITE_LINK_HOURS = int(os.getenv('INVITE_LINK_HOURS', '24'))


def get_admin_contact() -> str:
    """Get admin contact link."""
    if ADMIN_USERNAME:
        return f"https://t.me/{ADMIN_USERNAME}"
    return ""


def get_plan_price(plan_id: str) -> float:
    """Get price for a subscription plan."""
    plan = SUBSCRIPTION_PLANS.get(plan_id)
    return plan['price'] if plan else ACCESS_PRICE['amount']
