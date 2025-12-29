"""
Crypto payment verification module.
Automatically checks blockchain transactions for payment confirmation.
"""
import asyncio
import aiohttp
import logging
import os
from typing import Optional, Dict
from datetime import datetime, timedelta
from dotenv import load_dotenv

import config
import payment

load_dotenv()

logger = logging.getLogger(__name__)

# API endpoints
TRON_API = "https://api.trongrid.io/v1"
BLOCKCHAIN_API = "https://blockchain.info"
ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY', '')


async def check_tron_transaction(
    address: str, 
    amount: float, 
    timeout_minutes: int = 30
) -> Optional[Dict]:
    """
    Check USDT TRC20 transactions on TRON blockchain.
    
    Args:
        address: Wallet address to check
        amount: Expected payment amount
        timeout_minutes: How far back to check for transactions
        
    Returns:
        Transaction data if found, None otherwise
    """
    try:
        async with aiohttp.ClientSession() as session:
            url = f"{TRON_API}/accounts/{address}/transactions/trc20"
            params = {
                "only_confirmed": "true",
                "limit": 50,
                "contract_address": "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"  # USDT TRC20
            }
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"TRON API error: {response.status}")
                    return None
                    
                data = await response.json()
                
                if 'data' not in data or not data['data']:
                    return {'found': False, 'message': 'Transaction not found'}
                
                cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
                
                for tx in data['data']:
                    if tx.get('to') != address:
                        continue
                        
                    # USDT TRC20 has 6 decimals
                    tx_amount = float(tx.get('value', 0)) / 1_000_000
                    
                    if abs(tx_amount - amount) >= 0.01:
                        continue
                        
                    tx_time = datetime.fromtimestamp(
                        tx.get('block_timestamp', 0) / 1000
                    )
                    
                    if tx_time >= cutoff_time:
                        return {
                            'found': True,
                            'tx_hash': tx.get('transaction_id'),
                            'amount': tx_amount,
                            'timestamp': tx_time.isoformat(),
                            'network': 'TRC20'
                        }
                
                return {'found': False, 'message': 'Transaction not found'}
                    
    except Exception as e:
        logger.error(f"Error checking TRON transaction: {e}")
        return None


async def check_ethereum_transaction(
    address: str, 
    amount: float, 
    timeout_minutes: int = 30
) -> Optional[Dict]:
    """
    Check ETH/USDT ERC20 transactions on Ethereum blockchain.
    
    Args:
        address: Wallet address to check
        amount: Expected payment amount
        timeout_minutes: How far back to check for transactions
        
    Returns:
        Transaction data if found, None otherwise
    """
    try:
        async with aiohttp.ClientSession() as session:
            usdt_contract = "0xdAC17F958D2ee523a2206206994597C13D831ec7"
            
            url = "https://api.etherscan.io/api"
            params = {
                "module": "account",
                "action": "tokentx",
                "contractaddress": usdt_contract,
                "address": address,
                "page": 1,
                "offset": 50 if ETHERSCAN_API_KEY else 10,
                "startblock": 0,
                "endblock": 99999999,
                "sort": "desc"
            }
            
            if ETHERSCAN_API_KEY:
                params["apikey"] = ETHERSCAN_API_KEY
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"Etherscan API error: {response.status}")
                    return None
                    
                data = await response.json()
                
                if data.get('status') != '1' or not data.get('result'):
                    return {'found': False, 'message': 'Transaction not found'}
                
                cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
                
                for tx in data['result']:
                    if tx.get('to', '').lower() != address.lower():
                        continue
                        
                    # USDT has 6 decimals
                    tx_amount = float(tx.get('value', 0)) / 1_000_000
                    
                    if abs(tx_amount - amount) >= 0.01:
                        continue
                        
                    tx_time = datetime.fromtimestamp(int(tx.get('timeStamp', 0)))
                    
                    if tx_time >= cutoff_time:
                        return {
                            'found': True,
                            'tx_hash': tx.get('hash'),
                            'amount': tx_amount,
                            'timestamp': tx_time.isoformat(),
                            'network': 'ERC20'
                        }
                
                return {'found': False, 'message': 'Transaction not found'}
                    
    except Exception as e:
        logger.error(f"Error checking Ethereum transaction: {e}")
        return None


async def check_bitcoin_transaction(
    address: str, 
    amount: float, 
    timeout_minutes: int = 30
) -> Optional[Dict]:
    """
    Check BTC transactions on Bitcoin blockchain.
    
    Args:
        address: Wallet address to check
        amount: Expected payment amount
        timeout_minutes: How far back to check for transactions
        
    Returns:
        Transaction data if found, None otherwise
    """
    try:
        async with aiohttp.ClientSession() as session:
            url = f"{BLOCKCHAIN_API}/rawaddr/{address}"
            params = {"limit": 50}
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"Blockchain API error: {response.status}")
                    return None
                    
                data = await response.json()
                
                if 'txs' not in data:
                    return {'found': False, 'message': 'Transaction not found'}
                
                cutoff_time = datetime.now() - timedelta(minutes=timeout_minutes)
                
                for tx in data['txs']:
                    tx_time = datetime.fromtimestamp(tx.get('time', 0))
                    
                    if tx_time < cutoff_time:
                        continue
                        
                    for out in tx.get('out', []):
                        if out.get('addr') != address:
                            continue
                            
                        # BTC has 8 decimals
                        tx_amount = out.get('value', 0) / 100_000_000
                        
                        if abs(tx_amount - amount) < 0.0001:
                            return {
                                'found': True,
                                'tx_hash': tx.get('hash'),
                                'amount': tx_amount,
                                'timestamp': tx_time.isoformat(),
                                'network': 'BTC'
                            }
                
                return {'found': False, 'message': 'Transaction not found'}
                    
    except Exception as e:
        logger.error(f"Error checking Bitcoin transaction: {e}")
        return None


async def check_crypto_payment(payment_data: Dict) -> bool:
    """
    Check crypto payment across all supported networks.
    
    Args:
        payment_data: Payment record data
        
    Returns:
        True if payment found, False otherwise
    """
    if payment_data['status'] != 'pending':
        return False
    
    if payment_data['payment_method'] != 'crypto':
        return False
    
    amount = config.ACCESS_PRICE['amount']
    results = []
    
    # Check TRON (USDT TRC20)
    tron_result = await check_tron_transaction(
        config.CRYPTO_WALLETS['USDT_TRC20']['address'],
        amount
    )
    if tron_result and tron_result.get('found'):
        results.append(('TRC20', tron_result))
    
    # Check Ethereum (ETH/USDT ERC20)
    eth_result = await check_ethereum_transaction(
        config.CRYPTO_WALLETS['ETH']['address'],
        amount
    )
    if eth_result and eth_result.get('found'):
        results.append(('ERC20', eth_result))
    
    # Check Bitcoin
    btc_result = await check_bitcoin_transaction(
        config.CRYPTO_WALLETS['BTC']['address'],
        amount
    )
    if btc_result and btc_result.get('found'):
        results.append(('BTC', btc_result))
    
    if results:
        logger.info(
            f"Transaction found for payment {payment_data['payment_id']}: "
            f"{results[0]}"
        )
        return True
    
    return False


async def check_pending_payments():
    """Check all pending payments and auto-confirm if transaction found."""
    payments_data = payment.load_payments()
    pending_payments = [
        p for p in payments_data.values()
        if p['status'] == 'pending' and p['payment_method'] == 'crypto'
    ]
    
    if not pending_payments:
        return
    
    logger.info(f"Checking {len(pending_payments)} pending crypto payments...")
    
    for payment_data in pending_payments:
        try:
            if await check_crypto_payment(payment_data):
                payment_id = payment_data['payment_id']
                if payment.confirm_payment(payment_id):
                    logger.info(f"✅ Payment {payment_id} auto-confirmed!")
                else:
                    logger.warning(f"⚠️ Failed to confirm payment {payment_id}")
                
        except Exception as e:
            logger.error(
                f"Error checking payment {payment_data['payment_id']}: {e}"
            )


async def start_payment_checker(interval_minutes: int = 2):
    """Start background task for periodic payment checking."""
    logger.info(
        f"Auto payment checker started (interval: {interval_minutes} min)"
    )
    
    while True:
        try:
            await check_pending_payments()
        except Exception as e:
            logger.error(f"Error in payment checker: {e}")
        
        await asyncio.sleep(interval_minutes * 60)
