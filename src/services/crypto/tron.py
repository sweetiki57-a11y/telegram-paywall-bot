"""
TRON (TRC20) blockchain transaction checker.
"""
import asyncio
import aiohttp
import logging
from typing import Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

TRON_API = "https://api.trongrid.io/v1"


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

