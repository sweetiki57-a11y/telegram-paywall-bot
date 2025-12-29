"""
Keyboard builders for the bot.
All inline keyboards are defined here.
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from src.core.config import ADMIN_USERNAME, get_admin_contact, SUBSCRIPTION_PLANS


def get_welcome_keyboard(has_access: bool) -> InlineKeyboardMarkup:
    """Get welcome screen keyboard."""
    if has_access:
        keyboard = [
            [InlineKeyboardButton("🔗 Получить ссылку", callback_data='get_invite')],
            [InlineKeyboardButton("📊 Моя подписка", callback_data='my_subscription')],
            [InlineKeyboardButton("ℹ️ Помощь", callback_data='help')],
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("💎 Купить подписку", callback_data='choose_plan')],
            [InlineKeyboardButton("ℹ️ Помощь", callback_data='help')],
        ]
    
    return InlineKeyboardMarkup(keyboard)


def get_plan_selection_keyboard() -> InlineKeyboardMarkup:
    """Get subscription plan selection keyboard."""
    keyboard = []
    
    for plan_id, plan in SUBSCRIPTION_PLANS.items():
        button_text = f"📅 {plan['name']} — ${plan['price']:.0f}"
        keyboard.append([
            InlineKeyboardButton(button_text, callback_data=f'select_plan_{plan_id}')
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Назад", callback_data='back_to_start')
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_help_keyboard() -> InlineKeyboardMarkup:
    """Get help screen keyboard."""
    keyboard = [
        [InlineKeyboardButton("🔙 Назад", callback_data='back_to_start')],
        [InlineKeyboardButton("💎 Купить подписку", callback_data='choose_plan')],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Написать админу", url=get_admin_contact())
        ])
    
    return InlineKeyboardMarkup(keyboard)


def get_payment_keyboard(payment_id: str) -> InlineKeyboardMarkup:
    """Get payment screen keyboard."""
    keyboard = [
        [InlineKeyboardButton(
            "✅ Я оплатил", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Написать админу", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Назад", callback_data='choose_plan')
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_invite_keyboard(invite_link: str) -> InlineKeyboardMarkup:
    """Get invite link keyboard."""
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔗 Войти в группу", url=invite_link)
    ]])


def get_retry_keyboard(payment_id: str) -> InlineKeyboardMarkup:
    """Get retry payment check keyboard."""
    keyboard = [
        [InlineKeyboardButton(
            "🔄 Проверить снова", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Написать админу", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 В меню", callback_data='back_to_start')
    ])
    
    return InlineKeyboardMarkup(keyboard)


def get_subscription_keyboard() -> InlineKeyboardMarkup:
    """Get subscription info keyboard."""
    keyboard = [
        [InlineKeyboardButton("🔗 Получить ссылку", callback_data='get_invite')],
        [InlineKeyboardButton("🔄 Продлить подписку", callback_data='choose_plan')],
        [InlineKeyboardButton("🔙 Назад", callback_data='back_to_start')],
    ]
    
    return InlineKeyboardMarkup(keyboard)


def get_expired_keyboard() -> InlineKeyboardMarkup:
    """Get expired subscription keyboard."""
    keyboard = [
        [InlineKeyboardButton("💎 Оформить подписку", callback_data='choose_plan')],
    ]
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Написать админу", url=get_admin_contact())
        ])
    
    return InlineKeyboardMarkup(keyboard)


def get_error_keyboard() -> InlineKeyboardMarkup:
    """Get error screen keyboard."""
    keyboard = []
    
    if ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Написать админу", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Назад", callback_data='back_to_start')
    ])
    
    return InlineKeyboardMarkup(keyboard)
