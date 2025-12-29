"""
Unified crypto payment verification module.
Checks all supported blockchains for payment confirmation.
"""
import asyncio
import logging
from typing import Dict

from src.core import config
from src.services import payment
from .tron import check_tron_transaction
from .ethereum import check_ethereum_transaction
from .bitcoin import check_bitcoin_transaction

logger = logging.getLogger(__name__)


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

