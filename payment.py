"""
Payment management module.
Uses PostgreSQL for production, falls back to JSON for local testing.
"""
import os
import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

# Check if database is configured
DATABASE_URL = os.getenv('DATABASE_URL', '')
USE_DATABASE = bool(DATABASE_URL)

if USE_DATABASE:
    import database as db
    logger.info("Using PostgreSQL database for payments")
else:
    logger.info("Using JSON file for payments (local mode)")

# JSON fallback for local development
PAYMENTS_FILE = Path('payments.json')


def _load_json_payments() -> Dict:
    """Load payments from JSON file."""
    if not PAYMENTS_FILE.exists():
        return {}
    try:
        with open(PAYMENTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def _save_json_payments(payments: Dict) -> None:
    """Save payments to JSON file."""
    with open(PAYMENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(payments, f, ensure_ascii=False, indent=2)


# Public API - works with both DB and JSON

def init():
    """Initialize storage (create tables if using DB)."""
    if USE_DATABASE:
        db.init_db()


def create_payment(user_id: int, username: str) -> str:
    """Create a new payment record."""
    if USE_DATABASE:
        return db.create_payment(user_id, username)
    
    # JSON fallback
    payments = _load_json_payments()
    
    payment_id = hashlib.md5(
        f"{user_id}_{username}_{datetime.now().isoformat()}".encode()
    ).hexdigest()[:12]
    
    payments[payment_id] = {
        'payment_id': payment_id,
        'user_id': user_id,
        'username': username,
        'status': 'pending',
        'created_at': datetime.now().isoformat(),
        'confirmed_at': None,
        'processed': False
    }
    
    _save_json_payments(payments)
    return payment_id


def get_payment(payment_id: str) -> Optional[Dict]:
    """Get payment by ID."""
    if USE_DATABASE:
        return db.get_payment(payment_id)
    
    payments = _load_json_payments()
    return payments.get(payment_id)


def confirm_payment(payment_id: str) -> bool:
    """Confirm a payment."""
    if USE_DATABASE:
        return db.confirm_payment(payment_id)
    
    payments = _load_json_payments()
    if payment_id in payments and payments[payment_id]['status'] == 'pending':
        payments[payment_id]['status'] = 'confirmed'
        payments[payment_id]['confirmed_at'] = datetime.now().isoformat()
        _save_json_payments(payments)
        return True
    return False


def reject_payment(payment_id: str) -> bool:
    """Reject a payment."""
    if USE_DATABASE:
        return db.reject_payment(payment_id)
    
    payments = _load_json_payments()
    if payment_id in payments:
        payments[payment_id]['status'] = 'rejected'
        _save_json_payments(payments)
        return True
    return False


def mark_payment_processed(payment_id: str) -> bool:
    """Mark payment as processed."""
    if USE_DATABASE:
        return db.mark_payment_processed(payment_id)
    
    payments = _load_json_payments()
    if payment_id in payments:
        payments[payment_id]['processed'] = True
        _save_json_payments(payments)
        return True
    return False


def has_access(user_id: int) -> bool:
    """Check if user has access."""
    if USE_DATABASE:
        return db.has_access(user_id)
    
    payments = _load_json_payments()
    return any(
        p['user_id'] == user_id and p['status'] == 'confirmed'
        for p in payments.values()
    )


def get_user_payment(user_id: int) -> Optional[Dict]:
    """Get user's latest confirmed payment."""
    if USE_DATABASE:
        return db.get_user_confirmed_payment(user_id)
    
    payments = _load_json_payments()
    user_payments = [
        p for p in payments.values()
        if p['user_id'] == user_id and p['status'] == 'confirmed'
    ]
    if user_payments:
        return sorted(user_payments, key=lambda x: x['created_at'], reverse=True)[0]
    return None


def get_pending_payments() -> List[Dict]:
    """Get all pending payments."""
    if USE_DATABASE:
        return db.get_pending_payments()
    
    payments = _load_json_payments()
    return [p for p in payments.values() if p['status'] == 'pending']


def get_unprocessed_confirmed_payments() -> List[Dict]:
    """Get confirmed payments not yet processed."""
    if USE_DATABASE:
        return db.get_unprocessed_confirmed_payments()
    
    payments = _load_json_payments()
    return [
        p for p in payments.values()
        if p['status'] == 'confirmed' and not p.get('processed', False)
    ]


def get_payment_stats() -> Dict:
    """Get payment statistics."""
    if USE_DATABASE:
        return db.get_payment_stats()
    
    payments = _load_json_payments()
    return {
        'total': len(payments),
        'pending': len([p for p in payments.values() if p['status'] == 'pending']),
        'confirmed': len([p for p in payments.values() if p['status'] == 'confirmed']),
        'rejected': len([p for p in payments.values() if p['status'] == 'rejected'])
    }


# Invite link operations (only available with database)

def save_invite_link(payment_id: str, user_id: int, invite_link: str, expires_at) -> Optional[int]:
    """Save invite link (requires database)."""
    if USE_DATABASE:
        return db.save_invite_link(payment_id, user_id, invite_link, expires_at)
    
    # For local testing, just log it
    logger.info(f"[LOCAL] Would save invite link for user {user_id}: {invite_link}")
    return None


def get_user_active_invite(user_id: int) -> Optional[Dict]:
    """Get user's active invite link."""
    if USE_DATABASE:
        return db.get_user_active_invite(user_id)
    return None


def mark_invite_used(invite_id: int) -> bool:
    """Mark invite as used."""
    if USE_DATABASE:
        return db.mark_invite_used(invite_id)
    return False


def get_invite_stats() -> Dict:
    """Get invite statistics."""
    if USE_DATABASE:
        return db.get_invite_stats()
    return {'total': 0, 'used': 0, 'active': 0, 'expired': 0}


def cleanup_expired() -> int:
    """Cleanup expired data."""
    if USE_DATABASE:
        return db.cleanup_expired_invites()
    return 0


# Legacy functions for compatibility
def load_payments() -> Dict:
    """Load all payments (legacy compatibility)."""
    if USE_DATABASE:
        # Return as dict for compatibility
        payments = {}
        for p in db.get_pending_payments():
            payments[p['payment_id']] = p
        return payments
    return _load_json_payments()


def save_payments(payments: Dict) -> None:
    """Save payments (legacy, JSON only)."""
    if not USE_DATABASE:
        _save_json_payments(payments)
