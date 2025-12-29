"""
Ethereum (ERC20) blockchain transaction checker.
"""
import os
import asyncio
import aiohttp
import logging
from typing import Dict
from datetime import datetime, timedelta

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY', '')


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

