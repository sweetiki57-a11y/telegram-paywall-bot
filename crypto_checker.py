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

# Custom exceptions
class BlockchainAPIError(Exception):
    """Raised when blockchain API returns an error."""
    pass


class NetworkError(Exception):
    """Raised when network connection fails."""
    pass


async def check_tron_transaction(
    address: str, 
    amount: float, 
    timeout_minutes: int = 30
) -> Dict:
    """
    Check USDT TRC20 transactions on TRON blockchain.
    
    Args:
        address: Wallet address to check
        amount: Expected payment amount
        timeout_minutes: How far back to check for transactions
        
    Returns:
        Dict with 'found', 'error', and transaction data
    """
    try:
        async with aiohttp.ClientSession() as session:
            url = f"{TRON_API}/accounts/{address}/transactions/trc20"
            params = {
                "only_confirmed": "true",
                "limit": 50,
                "contract_address": "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"  # USDT TRC20
            }
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"TRON API error: {response.status}")
                    return {
                        'found': False, 
                        'error': True, 
                        'message': f'TRON API error: {response.status}'
                    }
                    
                data = await response.json()
                
                if 'data' not in data or not data['data']:
                    return {'found': False, 'error': False, 'message': 'No transactions found'}
                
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
                            'error': False,
                            'tx_hash': tx.get('transaction_id'),
                            'amount': tx_amount,
                            'timestamp': tx_time.isoformat(),
                            'network': 'TRC20'
                        }
                
                return {'found': False, 'error': False, 'message': 'Transaction not found'}
                
    except aiohttp.ClientError as e:
        logger.error(f"Network error checking TRON: {e}")
        return {'found': False, 'error': True, 'message': f'Network error: {str(e)}'}
    except asyncio.TimeoutError:
        logger.error("Timeout checking TRON transaction")
        return {'found': False, 'error': True, 'message': 'Connection timeout'}
    except Exception as e:
        logger.error(f"Error checking TRON transaction: {e}")
        return {'found': False, 'error': True, 'message': str(e)}


async def check_ethereum_transaction(
    address: str, 
    amount: float, 
    timeout_minutes: int = 30
) -> Dict:
    """
    Check ETH/USDT ERC20 transactions on Ethereum blockchain.
    
    Args:
        address: Wallet address to check
        amount: Expected payment amount
        timeout_minutes: How far back to check for transactions
        
    Returns:
        Dict with 'found', 'error', and transaction data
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
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"Etherscan API error: {response.status}")
                    return {
                        'found': False, 
                        'error': True, 
                        'message': f'Etherscan API error: {response.status}'
                    }
                    
                data = await response.json()
                
                if data.get('status') != '1' or not data.get('result'):
                    return {'found': False, 'error': False, 'message': 'No transactions found'}
                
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
                            'error': False,
                            'tx_hash': tx.get('hash'),
                            'amount': tx_amount,
                            'timestamp': tx_time.isoformat(),
                            'network': 'ERC20'
                        }
                
                return {'found': False, 'error': False, 'message': 'Transaction not found'}
                
    except aiohttp.ClientError as e:
        logger.error(f"Network error checking Ethereum: {e}")
        return {'found': False, 'error': True, 'message': f'Network error: {str(e)}'}
    except asyncio.TimeoutError:
        logger.error("Timeout checking Ethereum transaction")
        return {'found': False, 'error': True, 'message': 'Connection timeout'}
    except Exception as e:
        logger.error(f"Error checking Ethereum transaction: {e}")
        return {'found': False, 'error': True, 'message': str(e)}


async def check_bitcoin_transaction(
    address: str, 
    amount: float, 
    timeout_minutes: int = 30
) -> Dict:
    """
    Check BTC transactions on Bitcoin blockchain.
    
    Args:
        address: Wallet address to check
        amount: Expected payment amount
        timeout_minutes: How far back to check for transactions
        
    Returns:
        Dict with 'found', 'error', and transaction data
    """
    try:
        async with aiohttp.ClientSession() as session:
            url = f"{BLOCKCHAIN_API}/rawaddr/{address}"
            params = {"limit": 50}
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(url, params=params, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"Blockchain API error: {response.status}")
                    return {
                        'found': False, 
                        'error': True, 
                        'message': f'Blockchain API error: {response.status}'
                    }
                    
                data = await response.json()
                
                if 'txs' not in data:
                    return {'found': False, 'error': False, 'message': 'No transactions found'}
                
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
                                'error': False,
                                'tx_hash': tx.get('hash'),
                                'amount': tx_amount,
                                'timestamp': tx_time.isoformat(),
                                'network': 'BTC'
                            }
                
                return {'found': False, 'error': False, 'message': 'Transaction not found'}
                
    except aiohttp.ClientError as e:
        logger.error(f"Network error checking Bitcoin: {e}")
        return {'found': False, 'error': True, 'message': f'Network error: {str(e)}'}
    except asyncio.TimeoutError:
        logger.error("Timeout checking Bitcoin transaction")
        return {'found': False, 'error': True, 'message': 'Connection timeout'}
    except Exception as e:
        logger.error(f"Error checking Bitcoin transaction: {e}")
        return {'found': False, 'error': True, 'message': str(e)}


async def check_crypto_payment(payment_data: Dict) -> Dict:
    """
    Check crypto payment across all supported networks.
    
    Args:
        payment_data: Payment record data
        
    Returns:
        Dict with 'found', 'error', 'network_error' and details
    """
    if payment_data['status'] != 'pending':
        return {'found': False, 'error': False, 'message': 'Payment not pending'}
    
    amount = config.ACCESS_PRICE['amount']
    results = []
    errors = []
    
    # Check TRON (USDT TRC20)
    tron_result = await check_tron_transaction(
        config.CRYPTO_WALLETS['USDT_TRC20']['address'],
        amount
    )
    if tron_result.get('found'):
        return {**tron_result, 'network_error': False}
    if tron_result.get('error'):
        errors.append(('TRC20', tron_result.get('message')))
    
    # Check Ethereum (ETH/USDT ERC20)
    eth_result = await check_ethereum_transaction(
        config.CRYPTO_WALLETS['ETH']['address'],
        amount
    )
    if eth_result.get('found'):
        return {**eth_result, 'network_error': False}
    if eth_result.get('error'):
        errors.append(('ERC20', eth_result.get('message')))
    
    # Check Bitcoin
    btc_result = await check_bitcoin_transaction(
        config.CRYPTO_WALLETS['BTC']['address'],
        amount
    )
    if btc_result.get('found'):
        return {**btc_result, 'network_error': False}
    if btc_result.get('error'):
        errors.append(('BTC', btc_result.get('message')))
    
    # If all checks had errors, report network error
    if len(errors) == 3:
        return {
            'found': False,
            'error': True,
            'network_error': True,
            'message': 'All blockchain APIs failed',
            'details': errors
        }
    
    return {
        'found': False,
        'error': False,
        'network_error': False,
        'message': 'Transaction not found'
    }


async def check_pending_payments() -> Dict:
    """
    Check all pending payments and auto-confirm if transaction found.
    
    Returns:
        Dict with statistics about checked payments
    """
    payments_data = payment.load_payments()
    pending_payments = [
        p for p in payments_data.values()
        if p['status'] == 'pending'
    ]
    
    stats = {
        'checked': 0,
        'confirmed': 0,
        'errors': 0
    }
    
    if not pending_payments:
        return stats
    
    logger.info(f"Checking {len(pending_payments)} pending crypto payments...")
    
    for payment_data in pending_payments:
        stats['checked'] += 1
        try:
            result = await check_crypto_payment(payment_data)
            
            if result.get('found'):
                payment_id = payment_data['payment_id']
                if payment.confirm_payment(payment_id):
                    stats['confirmed'] += 1
                    logger.info(f"✅ Payment {payment_id} auto-confirmed!")
            elif result.get('error'):
                stats['errors'] += 1
                
        except Exception as e:
            stats['errors'] += 1
            logger.error(
                f"Error checking payment {payment_data['payment_id']}: {e}"
            )
    
    return stats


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
