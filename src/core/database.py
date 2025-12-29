"""
Database module for PostgreSQL connection and operations.
Provides persistent storage for payments, subscriptions, and invite links.
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

from .config import DATABASE_URL

logger = logging.getLogger(__name__)


def get_connection():
    """Get database connection."""
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL not configured")
    
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


@contextmanager
def get_db():
    """Context manager for database connection."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        conn.close()


def init_db():
    """Initialize database tables."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Create payments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id SERIAL PRIMARY KEY,
                payment_id VARCHAR(12) UNIQUE NOT NULL,
                user_id BIGINT NOT NULL,
                username VARCHAR(255),
                plan_id VARCHAR(20) DEFAULT '1_month',
                amount DECIMAL(10, 2),
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT NOW(),
                confirmed_at TIMESTAMP,
                processed BOOLEAN DEFAULT FALSE
            )
        """)
        
        # Create subscriptions table (allowlist with expiry)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id SERIAL PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                username VARCHAR(255),
                plan_id VARCHAR(20) NOT NULL,
                payment_id VARCHAR(12) REFERENCES payments(payment_id),
                started_at TIMESTAMP DEFAULT NOW(),
                expires_at TIMESTAMP NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create invite_links table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invite_links (
                id SERIAL PRIMARY KEY,
                payment_id VARCHAR(12) REFERENCES payments(payment_id),
                user_id BIGINT NOT NULL,
                invite_link TEXT NOT NULL,
                is_used BOOLEAN DEFAULT FALSE,
                expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT NOW(),
                used_at TIMESTAMP
            )
        """)
        
        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_payments_user_id 
            ON payments(user_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_payments_status 
            ON payments(status)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id 
            ON subscriptions(user_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_subscriptions_expires_at 
            ON subscriptions(expires_at)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_invite_links_user_id 
            ON invite_links(user_id)
        """)
        
        # Add new columns if they don't exist (for migration)
        try:
            cursor.execute("""
                ALTER TABLE payments ADD COLUMN IF NOT EXISTS plan_id VARCHAR(20) DEFAULT '1_month'
            """)
            cursor.execute("""
                ALTER TABLE payments ADD COLUMN IF NOT EXISTS amount DECIMAL(10, 2)
            """)
        except Exception:
            pass  # Column might already exist
        
        logger.info("✅ Database tables initialized")


# ============== Payment operations ==============

def create_payment(user_id: int, username: str, plan_id: str = '1_month', amount: float = 10.0) -> str:
    """Create a new payment record."""
    import hashlib
    
    payment_id = hashlib.md5(
        f"{user_id}_{username}_{datetime.now().isoformat()}".encode()
    ).hexdigest()[:12]
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO payments (payment_id, user_id, username, plan_id, amount, status, created_at)
            VALUES (%s, %s, %s, %s, %s, 'pending', NOW())
            RETURNING payment_id
        """, (payment_id, user_id, username, plan_id, amount))
        
        result = cursor.fetchone()
        return result['payment_id']


def get_payment(payment_id: str) -> Optional[Dict]:
    """Get payment by ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM payments WHERE payment_id = %s
        """, (payment_id,))
        
        result = cursor.fetchone()
        return dict(result) if result else None


def confirm_payment(payment_id: str) -> bool:
    """Confirm a payment."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE payments 
            SET status = 'confirmed', confirmed_at = NOW()
            WHERE payment_id = %s AND status = 'pending'
            RETURNING payment_id
        """, (payment_id,))
        
        result = cursor.fetchone()
        return result is not None


def reject_payment(payment_id: str) -> bool:
    """Reject a payment."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE payments 
            SET status = 'rejected'
            WHERE payment_id = %s
            RETURNING payment_id
        """, (payment_id,))
        
        result = cursor.fetchone()
        return result is not None


def mark_payment_processed(payment_id: str) -> bool:
    """Mark payment as processed (invite link sent)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE payments 
            SET processed = TRUE
            WHERE payment_id = %s
            RETURNING payment_id
        """, (payment_id,))
        
        result = cursor.fetchone()
        return result is not None


def get_user_confirmed_payment(user_id: int) -> Optional[Dict]:
    """Get user's latest confirmed payment."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM payments 
            WHERE user_id = %s AND status = 'confirmed'
            ORDER BY confirmed_at DESC
            LIMIT 1
        """, (user_id,))
        
        result = cursor.fetchone()
        return dict(result) if result else None


def get_pending_payments() -> List[Dict]:
    """Get all pending payments."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM payments 
            WHERE status = 'pending'
            ORDER BY created_at DESC
        """)
        
        return [dict(row) for row in cursor.fetchall()]


def get_unprocessed_confirmed_payments() -> List[Dict]:
    """Get confirmed payments that haven't been processed yet."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM payments 
            WHERE status = 'confirmed' AND processed = FALSE
            ORDER BY confirmed_at ASC
        """)
        
        return [dict(row) for row in cursor.fetchall()]


def get_payment_stats() -> Dict:
    """Get payment statistics."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status = 'pending') as pending,
                COUNT(*) FILTER (WHERE status = 'confirmed') as confirmed,
                COUNT(*) FILTER (WHERE status = 'rejected') as rejected
            FROM payments
        """)
        
        result = cursor.fetchone()
        return dict(result) if result else {
            'total': 0, 'pending': 0, 'confirmed': 0, 'rejected': 0
        }


# ============== Subscription operations ==============

def create_subscription(
    user_id: int, 
    username: str, 
    plan_id: str, 
    payment_id: str,
    duration_days: int
) -> int:
    """Create or update user subscription."""
    expires_at = datetime.now() + timedelta(days=duration_days)
    
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Upsert - update if exists, insert if not
        cursor.execute("""
            INSERT INTO subscriptions (user_id, username, plan_id, payment_id, started_at, expires_at, is_active)
            VALUES (%s, %s, %s, %s, NOW(), %s, TRUE)
            ON CONFLICT (user_id) 
            DO UPDATE SET 
                plan_id = EXCLUDED.plan_id,
                payment_id = EXCLUDED.payment_id,
                started_at = NOW(),
                expires_at = EXCLUDED.expires_at,
                is_active = TRUE
            RETURNING id
        """, (user_id, username, plan_id, payment_id, expires_at))
        
        result = cursor.fetchone()
        logger.info(f"✅ Subscription created for user {user_id}, expires: {expires_at}")
        return result['id']


def get_user_subscription(user_id: int) -> Optional[Dict]:
    """Get user's active subscription."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM subscriptions 
            WHERE user_id = %s AND is_active = TRUE
            LIMIT 1
        """, (user_id,))
        
        result = cursor.fetchone()
        return dict(result) if result else None


def has_active_subscription(user_id: int) -> bool:
    """Check if user has active (non-expired) subscription."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id FROM subscriptions 
            WHERE user_id = %s 
              AND is_active = TRUE 
              AND expires_at > NOW()
            LIMIT 1
        """, (user_id,))
        
        return cursor.fetchone() is not None


def has_access(user_id: int) -> bool:
    """Check if user has access (active subscription)."""
    return has_active_subscription(user_id)


def get_expired_subscriptions() -> List[Dict]:
    """Get all expired but still active subscriptions (need to be kicked)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM subscriptions 
            WHERE is_active = TRUE AND expires_at <= NOW()
            ORDER BY expires_at ASC
        """)
        
        return [dict(row) for row in cursor.fetchall()]


def deactivate_subscription(user_id: int) -> bool:
    """Deactivate user's subscription."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE subscriptions 
            SET is_active = FALSE
            WHERE user_id = %s
            RETURNING id
        """, (user_id,))
        
        result = cursor.fetchone()
        if result:
            logger.info(f"❌ Subscription deactivated for user {user_id}")
        return result is not None


def get_subscription_stats() -> Dict:
    """Get subscription statistics."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE is_active = TRUE AND expires_at > NOW()) as active,
                COUNT(*) FILTER (WHERE is_active = TRUE AND expires_at <= NOW()) as expired,
                COUNT(*) FILTER (WHERE is_active = FALSE) as deactivated
            FROM subscriptions
        """)
        
        result = cursor.fetchone()
        return dict(result) if result else {
            'total': 0, 'active': 0, 'expired': 0, 'deactivated': 0
        }


def get_expiring_soon_subscriptions(days: int = 3) -> List[Dict]:
    """Get subscriptions expiring within specified days."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM subscriptions 
            WHERE is_active = TRUE 
              AND expires_at > NOW()
              AND expires_at <= NOW() + INTERVAL '%s days'
            ORDER BY expires_at ASC
        """, (days,))
        
        return [dict(row) for row in cursor.fetchall()]


# ============== Invite link operations ==============

def save_invite_link(
    payment_id: str, 
    user_id: int, 
    invite_link: str, 
    expires_at: datetime
) -> int:
    """Save a one-time invite link."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO invite_links 
            (payment_id, user_id, invite_link, expires_at, created_at)
            VALUES (%s, %s, %s, %s, NOW())
            RETURNING id
        """, (payment_id, user_id, invite_link, expires_at))
        
        result = cursor.fetchone()
        return result['id']


def get_user_active_invite(user_id: int) -> Optional[Dict]:
    """Get user's active (unused, not expired) invite link."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM invite_links 
            WHERE user_id = %s 
              AND is_used = FALSE 
              AND expires_at > NOW()
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))
        
        result = cursor.fetchone()
        return dict(result) if result else None


def mark_invite_used(invite_id: int) -> bool:
    """Mark invite link as used."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE invite_links 
            SET is_used = TRUE, used_at = NOW()
            WHERE id = %s
            RETURNING id
        """, (invite_id,))
        
        result = cursor.fetchone()
        return result is not None


def get_invite_stats() -> Dict:
    """Get invite link statistics."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE is_used = TRUE) as used,
                COUNT(*) FILTER (WHERE is_used = FALSE AND expires_at > NOW()) as active,
                COUNT(*) FILTER (WHERE is_used = FALSE AND expires_at <= NOW()) as expired
            FROM invite_links
        """)
        
        result = cursor.fetchone()
        return dict(result) if result else {
            'total': 0, 'used': 0, 'active': 0, 'expired': 0
        }


def cleanup_expired_invites() -> int:
    """Delete expired unused invite links (older than 7 days)."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM invite_links 
            WHERE is_used = FALSE 
              AND expires_at < NOW() - INTERVAL '7 days'
            RETURNING id
        """)
        
        deleted = cursor.rowcount
        if deleted > 0:
            logger.info(f"Cleaned up {deleted} expired invite links")
        return deleted
