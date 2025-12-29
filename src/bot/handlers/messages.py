"""
Text message handler for the bot.
Handles all non-command text messages.
"""
from telegram import Update
from telegram.ext import ContextTypes

from src.services import payment
from src.bot.texts import MESSAGES
from src.bot.keyboards import get_welcome_keyboard


async def handle_message(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle text messages."""
    user_id = update.effective_user.id
    has_access = payment.has_access(user_id)
    
    reply_markup = get_welcome_keyboard(has_access)
    
    await update.message.reply_text(
        MESSAGES['message_response'],
        reply_markup=reply_markup,
        parse_mode='HTML'
    )

