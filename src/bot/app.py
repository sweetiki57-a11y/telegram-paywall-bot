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
from src.services.crypto import check_pending_payments
from src.bot.handlers import (
    start,
    help_command,
    confirm_payment_command,
    stats_command,
    button_callback,
    handle_message
)
from src.bot.handlers.callbacks import send_invite_to_user, notify_admin_success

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
    
    # Start auto payment checker (every 2 minutes)
    job_queue = application.job_queue
    if job_queue:
        job_queue.run_repeating(
            auto_check_payments,
            interval=120,
            first=10
        )
        logger.info("✅ Auto payment checker enabled (interval: 2 minutes)")
    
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
        
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except ValueError as e:
        logger.error(str(e))

