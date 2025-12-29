"""
Subscription management service.
Handles subscription creation, checking, and expiry.
"""
import logging
from datetime import datetime
from typing import Optional, Dict, List

from src.core.config import DATABASE_URL, SUBSCRIPTION_PLANS

logger = logging.getLogger(__name__)

# Check if database is configured
USE_DATABASE = bool(DATABASE_URL)

if USE_DATABASE:
    from src.core import database as db


def create_subscription(
    user_id: int,
    username: str,
    plan_id: str,
    payment_id: str
) -> Optional[int]:
    """Create a subscription for user after payment confirmation."""
    if not USE_DATABASE:
        logger.info(f"[LOCAL] Would create subscription for user {user_id}, plan: {plan_id}")
        return None
    
    plan = SUBSCRIPTION_PLANS.get(plan_id)
    if not plan:
        logger.error(f"Unknown plan: {plan_id}")
        return None
    
    duration_days = plan['duration_days']
    return db.create_subscription(user_id, username, plan_id, payment_id, duration_days)


def get_user_subscription(user_id: int) -> Optional[Dict]:
    """Get user's current subscription."""
    if USE_DATABASE:
        return db.get_user_subscription(user_id)
    return None


def has_active_subscription(user_id: int) -> bool:
    """Check if user has active subscription."""
    if USE_DATABASE:
        return db.has_active_subscription(user_id)
    return False


def get_expired_subscriptions() -> List[Dict]:
    """Get all expired subscriptions that need to be processed."""
    if USE_DATABASE:
        return db.get_expired_subscriptions()
    return []


def deactivate_subscription(user_id: int) -> bool:
    """Deactivate user's subscription."""
    if USE_DATABASE:
        return db.deactivate_subscription(user_id)
    return False


def get_subscription_stats() -> Dict:
    """Get subscription statistics."""
    if USE_DATABASE:
        return db.get_subscription_stats()
    return {'total': 0, 'active': 0, 'expired': 0, 'deactivated': 0}


def get_expiring_soon(days: int = 3) -> List[Dict]:
    """Get subscriptions expiring soon (for notifications)."""
    if USE_DATABASE:
        return db.get_expiring_soon_subscriptions(days)
    return []


def get_plan_info(plan_id: str) -> Optional[Dict]:
    """Get plan information."""
    return SUBSCRIPTION_PLANS.get(plan_id)


def get_all_plans() -> Dict:
    """Get all available subscription plans."""
    return SUBSCRIPTION_PLANS

