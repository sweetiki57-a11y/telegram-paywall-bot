"""
Invite link management service.
Handles one-time invite link creation and tracking.
"""
import logging
from datetime import datetime
from typing import Optional, Dict

from src.core.config import DATABASE_URL

logger = logging.getLogger(__name__)

# Check if database is configured
USE_DATABASE = bool(DATABASE_URL)

if USE_DATABASE:
    from src.core import database as db


def save_invite_link(
    payment_id: str, 
    user_id: int, 
    invite_link: str, 
    expires_at: datetime
) -> Optional[int]:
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

