"""
Bot configuration settings.
All sensitive data is loaded from environment variables.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Access price configuration
ACCESS_PRICE = {
    'amount': 10.0,  # Amount in USD
    'currency': 'USD'
}

# Crypto wallet configurations with network details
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

# Admin ID for manual payment confirmation (optional)
ADMIN_ID = os.getenv('ADMIN_ID', '')

# Card payment settings
CARD_PAYMENT = {
    'enabled': True,
    'provider': 'manual',  # 'manual' or 'telegram' (Telegram Payments API)
    'instructions': 'Pay using the details below and send a payment screenshot'
}
