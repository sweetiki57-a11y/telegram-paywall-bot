"""
Command handlers for the bot.
Handles /start, /help, /confirm, /stats commands.
"""
import logging
from telegram import Update
from telegram.ext import ContextTypes

from src.core import config
from src.services import payment
from src.services import subscription as sub_service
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
        message = MESSAGES['welcome_no_access']
    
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
            "❌ У вас нет прав для этой команды."
        )
        return
    
    if not context.args:
        await update.message.reply_text(
            "Использование: /confirm <payment_id>\n\n"
            "Пример: /confirm abc123def456"
        )
        return
    
    payment_id = context.args[0]
    payment_data = payment.get_payment(payment_id)
    
    if not payment_data:
        await update.message.reply_text(f"❌ Платёж {payment_id} не найден.")
        return
    
    if payment.confirm_payment(payment_id):
        # Create subscription
        plan_id = payment_data.get('plan_id', '1_month')
        username = payment_data.get('username', '')
        sub_service.create_subscription(
            user_id=payment_data['user_id'],
            username=username,
            plan_id=plan_id,
            payment_id=payment_id
        )
        
        # Send invite to user
        success = await send_invite_to_user(
            context, 
            payment_data['user_id'], 
            payment_id
        )
        
        if success:
            await update.message.reply_text(
                f"✅ Платёж {payment_id} подтверждён.\n"
                f"Подписка создана, ссылка отправлена пользователю {payment_data['user_id']}."
            )
        else:
            await update.message.reply_text(
                f"✅ Платёж {payment_id} подтверждён.\n"
                f"⚠️ Но не удалось отправить ссылку."
            )
    else:
        await update.message.reply_text(f"❌ Платёж {payment_id} не найден или уже подтверждён.")


async def stats_command(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Admin command to view statistics."""
    user_id = update.effective_user.id
    
    if str(user_id) != config.ADMIN_ID and config.ADMIN_ID:
        await update.message.reply_text(
            "❌ У вас нет прав для этой команды."
        )
        return
    
    from src.services import invite
    
    pay_stats = payment.get_payment_stats()
    inv_stats = invite.get_invite_stats()
    sub_stats = sub_service.get_subscription_stats()
    
    message = (
        "📊 <b>Статистика</b>\n\n"
        "<b>Платежи:</b>\n"
        f"📦 Всего: {pay_stats['total']}\n"
        f"⏳ Ожидают: {pay_stats['pending']}\n"
        f"✅ Подтверждены: {pay_stats['confirmed']}\n"
        f"❌ Отклонены: {pay_stats['rejected']}\n\n"
        "<b>Подписки:</b>\n"
        f"👥 Всего: {sub_stats['total']}\n"
        f"🟢 Активные: {sub_stats['active']}\n"
        f"🔴 Истекшие: {sub_stats['expired']}\n"
        f"⚫ Деактивированы: {sub_stats['deactivated']}\n\n"
        "<b>Ссылки-приглашения:</b>\n"
        f"🔗 Всего: {inv_stats['total']}\n"
        f"✅ Использованы: {inv_stats['used']}\n"
        f"🟢 Активные: {inv_stats['active']}\n"
        f"⏰ Истекшие: {inv_stats['expired']}"
    )
    
    await update.message.reply_text(message, parse_mode='HTML')
