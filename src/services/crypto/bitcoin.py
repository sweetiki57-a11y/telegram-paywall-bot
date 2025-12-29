"""
Bitcoin blockchain transaction checker.
"""
import asyncio
import aiohttp
import logging
from typing import Dict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

BLOCKCHAIN_API = "https://blockchain.info"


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

