"""
Payment management module.
Handles payment creation, confirmation, and access checking.
"""
import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List

PAYMENTS_FILE = Path('payments.json')


def load_payments() -> Dict:
    """Load payments data from file."""
    if not PAYMENTS_FILE.exists():
        return {}
    try:
        with open(PAYMENTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def save_payments(payments: Dict) -> None:
    """Save payments data to file."""
    with open(PAYMENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(payments, f, ensure_ascii=False, indent=2)


def create_payment(user_id: int, username: str, payment_method: str = 'crypto') -> str:
    """Create a payment record and return payment ID."""
    payments = load_payments()
    
    payment_id = hashlib.md5(
        f"{user_id}_{username}_{datetime.now().isoformat()}".encode()
    ).hexdigest()[:12]
    
    payment_data = {
        'payment_id': payment_id,
        'user_id': user_id,
        'username': username,
        'payment_method': payment_method,
        'status': 'pending',  # pending, confirmed, rejected
        'created_at': datetime.now().isoformat(),
        'confirmed_at': None
    }
    
    payments[payment_id] = payment_data
    save_payments(payments)
    
    return payment_id


def get_payment(payment_id: str) -> Optional[Dict]:
    """Get payment information by ID."""
    payments = load_payments()
    return payments.get(payment_id)


def confirm_payment(payment_id: str) -> bool:
    """Confirm a payment."""
    payments = load_payments()
    if payment_id in payments:
        payments[payment_id]['status'] = 'confirmed'
        payments[payment_id]['confirmed_at'] = datetime.now().isoformat()
        save_payments(payments)
        return True
    return False


def reject_payment(payment_id: str) -> bool:
    """Reject a payment."""
    payments = load_payments()
    if payment_id in payments:
        payments[payment_id]['status'] = 'rejected'
        save_payments(payments)
        return True
    return False


def get_user_payment(user_id: int) -> Optional[Dict]:
    """Get the user's latest confirmed payment."""
    payments = load_payments()
    user_payments = [
        p for p in payments.values()
        if p['user_id'] == user_id and p['status'] == 'confirmed'
    ]
    if user_payments:
        return sorted(user_payments, key=lambda x: x['created_at'], reverse=True)[0]
    return None


def get_pending_payments() -> List[Dict]:
    """Get all pending payments."""
    payments = load_payments()
    return [p for p in payments.values() if p['status'] == 'pending']


def has_access(user_id: int) -> bool:
    """Check if user has access (confirmed payment)."""
    return get_user_payment(user_id) is not None


def get_payment_stats() -> Dict:
    """Get payment statistics."""
    payments = load_payments()
    return {
        'total': len(payments),
        'pending': len([p for p in payments.values() if p['status'] == 'pending']),
        'confirmed': len([p for p in payments.values() if p['status'] == 'confirmed']),
        'rejected': len([p for p in payments.values() if p['status'] == 'rejected'])
    }
