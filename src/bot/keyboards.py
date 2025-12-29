"""
Keyboard builders for the bot.
All inline keyboards are defined here.
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from src.core.config import ADMIN_USERNAME, get_admin_contact


def get_welcome_keyboard(has_access: bool) -> InlineKeyboardMarkup:
    """Get welcome screen keyboard."""
    if has_access:
        keyboard = [
            [InlineKeyboardButton("🔗 Get Invite Link", callback_data='get_invite')],
            [InlineKeyboardButton("ℹ️ Help", callback_data='help')],
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("₿ Pay with Crypto", callback_data='pay_crypto')],
            [InlineKeyboardButton("ℹ️ Help", callback_data='help')],
        ]
    
    return InlineKeyboardMarkup(keyboard)


def get_help_keyboard() -> InlineKeyboardMarkup:
    """Get help screen keyboard."""
    keyboard = [
        [InlineKeyboardButton("🔙 Back", callback_data='back_to_start')],
        [InlineKeyboardButton("₿ Pay with Crypto", callback_data='pay_crypto')],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    return InlineKeyboardMarkup(keyboard)


def get_payment_keyboard(payment_id: str) -> InlineKeyboardMarkup:
    """Get payment screen keyboard."""
    keyboard = [
        [InlineKeyboardButton(
            "✅ I've paid", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Back", callback_data='back_to_start')
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_invite_keyboard(invite_link: str) -> InlineKeyboardMarkup:
    """Get invite link keyboard."""
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔗 Join Group", url=invite_link)
    ]])


def get_retry_keyboard(payment_id: str) -> InlineKeyboardMarkup:
    """Get retry payment check keyboard."""
    keyboard = [
        [InlineKeyboardButton(
            "🔄 Try again", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Main menu", callback_data='back_to_start')
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_error_keyboard() -> InlineKeyboardMarkup:
    """Get error screen keyboard."""
    keyboard = []
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Back", callback_data='back_to_start')
    ])
    
    return InlineKeyboardMarkup(keyboard)

