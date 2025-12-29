"""
Telegram Bot Application.
Main bot setup and initialization.
"""
import logging
from telegram import Update
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler, 
    filters
)

from src.core.config import BOT_TOKEN
from src.services import payment
from src.services import invite as invite_service
from src.services import subscription as sub_service
from src.services.crypto import check_pending_payments
from src.bot.handlers import (
    start,
    help_command,
    confirm_payment_command,
    stats_command,
    button_callback,
    handle_message
)
from src.bot.handlers.callbacks import (
    send_invite_to_user, 
    notify_admin_success,
    kick_user_from_group,
    notify_user_kicked,
    notify_admin_user_kicked
)

logger = logging.getLogger(__name__)


async def auto_check_payments(context) -> None:
    """Automatic payment checking job."""
    try:
        # Check blockchain for pending payments
        stats = await check_pending_payments()
        
        if stats['confirmed'] > 0:
            logger.info(f"Auto-confirmed {stats['confirmed']} payments")
        
        # Process confirmed but not yet processed payments
        unprocessed = payment.get_unprocessed_confirmed_payments()
        
        for p in unprocessed:
            try:
                success = await send_invite_to_user(
                    context, 
                    p['user_id'], 
                    p['payment_id']
                )
                
                if success:
                    await notify_admin_success(context, p)
                    logger.info(f"✅ Sent invite to user {p['user_id']}")
                    
            except Exception as e:
                logger.error(f"Error processing payment {p['payment_id']}: {e}")
        
        # Cleanup expired invites
        invite_service.cleanup_expired()
                
    except Exception as e:
        logger.error(f"Error in auto payment check: {e}")


async def check_expired_subscriptions(context) -> None:
    """Check and process expired subscriptions - kick users from group."""
    try:
        expired = sub_service.get_expired_subscriptions()
        
        if not expired:
            return
        
        logger.info(f"Found {len(expired)} expired subscriptions to process")
        
        for sub in expired:
            user_id = sub['user_id']
            username = sub.get('username', 'Unknown')
            
            try:
                # Kick user from group
                kicked = await kick_user_from_group(context, user_id)
                
                if kicked:
                    # Notify user
                    await notify_user_kicked(context, user_id)
                    
                    # Notify admin
                    await notify_admin_user_kicked(context, user_id, username)
                    
                    logger.info(f"👢 Processed expired subscription for user {user_id}")
                
                # Deactivate subscription regardless
                sub_service.deactivate_subscription(user_id)
                
            except Exception as e:
                logger.error(f"Error processing expired subscription for user {user_id}: {e}")
                # Still deactivate
                sub_service.deactivate_subscription(user_id)
        
    except Exception as e:
        logger.error(f"Error in expired subscriptions check: {e}")


async def notify_expiring_subscriptions(context) -> None:
    """Notify users about expiring subscriptions."""
    try:
        expiring = sub_service.get_expiring_soon(days=3)
        
        for sub in expiring:
            user_id = sub['user_id']
            expires_at = sub['expires_at']
            
            if hasattr(expires_at, 'days'):
                days_left = (expires_at - __import__('datetime').datetime.now()).days
            else:
                from datetime import datetime
                expires_at = datetime.fromisoformat(str(expires_at))
                days_left = (expires_at - datetime.now()).days
            
            if days_left in [3, 1]:  # Notify at 3 days and 1 day
                try:
                    from src.bot.texts import MESSAGES
                    from src.bot.keyboards import get_plan_selection_keyboard
                    
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=MESSAGES['subscription_expiring_soon'].format(days=days_left),
                        reply_markup=get_plan_selection_keyboard(),
                        parse_mode='HTML'
                    )
                    logger.info(f"📧 Notified user {user_id} about expiring subscription")
                except Exception as e:
                    logger.error(f"Error notifying user {user_id}: {e}")
                    
    except Exception as e:
        logger.error(f"Error in expiring subscriptions notification: {e}")


async def post_init(application) -> None:
    """Initialize database on startup."""
    payment.init()
    logger.info("✅ Payment system initialized")


def create_application() -> Application:
    """Create and configure the bot application."""
    if not BOT_TOKEN:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN not found in environment!\n"
            "Create a .env file and add TELEGRAM_BOT_TOKEN=your_token"
        )
    
    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    
    # Register command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("confirm", confirm_payment_command))
    application.add_handler(CommandHandler("stats", stats_command))
    
    # Register button handler
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Register message handler
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )
    
    # Setup job queue for periodic tasks
    job_queue = application.job_queue
    if job_queue:
        # Auto payment checker (every 2 minutes)
        job_queue.run_repeating(
            auto_check_payments,
            interval=120,
            first=10
        )
        logger.info("✅ Auto payment checker enabled (interval: 2 minutes)")
        
        # Expired subscriptions checker (every 1 hour)
        job_queue.run_repeating(
            check_expired_subscriptions,
            interval=3600,
            first=60
        )
        logger.info("✅ Expired subscriptions checker enabled (interval: 1 hour)")
        
        # Expiring soon notifications (every 12 hours)
        job_queue.run_repeating(
            notify_expiring_subscriptions,
            interval=43200,
            first=300
        )
        logger.info("✅ Expiring notifications enabled (interval: 12 hours)")
    
    return application


def main() -> None:
    """Main function to start the bot."""
    # Logging setup
    logging.basicConfig(
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        level=logging.INFO
    )
    
    try:
        application = create_application()
        
        logger.info("Bot started...")
        logger.info("🔍 Auto payment verification active!")
        logger.info("🔗 One-time invite links enabled!")
        logger.info("📅 Subscription system active!")
        logger.info("👢 Auto-kick for expired subscriptions enabled!")
        
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except ValueError as e:
        logger.error(str(e))
