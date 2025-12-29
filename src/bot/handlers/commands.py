"""
Command handlers for the bot.
Handles /start, /help, /confirm, /stats commands.
"""
import logging
from telegram import Update
from telegram.ext import ContextTypes

from src.core import config
from src.services import payment
from src.bot.texts import MESSAGES
from src.bot.keyboards import get_welcome_keyboard, get_help_keyboard
from src.bot.handlers.callbacks import send_invite_to_user

logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user_id = update.effective_user.id
    has_access = payment.has_access(user_id)
    
    if has_access:
        message = MESSAGES['welcome_access']
    else:
        message = MESSAGES['welcome_no_access'].format(
            amount=config.ACCESS_PRICE['amount'],
            currency=config.ACCESS_PRICE['currency']
        )
    
    reply_markup = get_welcome_keyboard(has_access)
    await update.message.reply_text(
        message,
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    reply_markup = get_help_keyboard()
    
    await update.message.reply_text(
        MESSAGES['help'],
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def confirm_payment_command(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Admin command to confirm payment manually."""
    user_id = update.effective_user.id
    
    if str(user_id) != config.ADMIN_ID and config.ADMIN_ID:
        await update.message.reply_text(
            "❌ You don't have permission for this command."
        )
        return
    
    if not context.args:
        await update.message.reply_text(
            "Usage: /confirm <payment_id>\n\n"
            "Example: /confirm abc123def456"
        )
        return
    
    payment_id = context.args[0]
    
    if payment.confirm_payment(payment_id):
        payment_data = payment.get_payment(payment_id)
        
        # Send invite to user
        success = await send_invite_to_user(
            context, 
            payment_data['user_id'], 
            payment_id
        )
        
        if success:
            await update.message.reply_text(
                f"✅ Payment {payment_id} confirmed.\n"
                f"Invite link sent to user {payment_data['user_id']}."
            )
        else:
            await update.message.reply_text(
                f"✅ Payment {payment_id} confirmed.\n"
                f"⚠️ But failed to send invite to user."
            )
    else:
        await update.message.reply_text(f"❌ Payment {payment_id} not found.")


async def stats_command(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Admin command to view statistics."""
    user_id = update.effective_user.id
    
    if str(user_id) != config.ADMIN_ID and config.ADMIN_ID:
        await update.message.reply_text(
            "❌ You don't have permission for this command."
        )
        return
    
    from src.services import invite
    
    pay_stats = payment.get_payment_stats()
    inv_stats = invite.get_invite_stats()
    
    message = (
        "📊 <b>Statistics</b>\n\n"
        "<b>Payments:</b>\n"
        f"📦 Total: {pay_stats['total']}\n"
        f"⏳ Pending: {pay_stats['pending']}\n"
        f"✅ Confirmed: {pay_stats['confirmed']}\n"
        f"❌ Rejected: {pay_stats['rejected']}\n\n"
        "<b>Invite Links:</b>\n"
        f"🔗 Total: {inv_stats['total']}\n"
        f"✅ Used: {inv_stats['used']}\n"
        f"🟢 Active: {inv_stats['active']}\n"
        f"⏰ Expired: {inv_stats['expired']}"
    )
    
    await update.message.reply_text(message, parse_mode='HTML')

