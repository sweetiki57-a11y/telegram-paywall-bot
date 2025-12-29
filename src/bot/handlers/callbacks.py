"""
Callback query handlers for the bot.
Handles all inline button interactions.
"""
import logging
from datetime import datetime, timedelta

from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import TelegramError

from src.core import config
from src.services import payment
from src.services import invite as invite_service
from src.services import subscription as sub_service
from src.services.crypto import check_crypto_payment
from src.bot.texts import MESSAGES
from src.bot import keyboards

logger = logging.getLogger(__name__)


async def create_one_time_invite(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int,
    payment_id: str
) -> str:
    """Create a one-time invite link for the group."""
    if not config.PRIVATE_GROUP_ID:
        logger.error("PRIVATE_GROUP_ID not configured")
        return ""
    
    try:
        # Calculate expiration time
        expire_date = datetime.now() + timedelta(hours=config.INVITE_LINK_HOURS)
        
        # Create invite link with member_limit=1 (one-time use)
        invite = await context.bot.create_chat_invite_link(
            chat_id=config.PRIVATE_GROUP_ID,
            member_limit=1,
            expire_date=expire_date,
            name=f"User_{user_id}_{payment_id[:6]}"
        )
        
        # Save to database
        invite_service.save_invite_link(
            payment_id=payment_id,
            user_id=user_id,
            invite_link=invite.invite_link,
            expires_at=expire_date
        )
        
        logger.info(f"Created one-time invite for user {user_id}: {invite.invite_link}")
        return invite.invite_link
        
    except TelegramError as e:
        logger.error(f"Error creating invite link: {e}")
        return ""


async def send_invite_to_user(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int,
    payment_id: str
) -> bool:
    """Send invite link to user."""
    # Check if user already has an active invite
    existing_invite = invite_service.get_user_active_invite(user_id)
    if existing_invite:
        invite_link = existing_invite['invite_link']
    else:
        invite_link = await create_one_time_invite(context, user_id, payment_id)
    
    if not invite_link:
        logger.error(f"Failed to get/create invite for user {user_id}")
        return False
    
    reply_markup = keyboards.get_invite_keyboard(invite_link)
    
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=MESSAGES['invite_link_sent'].format(hours=config.INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        
        payment.mark_payment_processed(payment_id)
        return True
        
    except TelegramError as e:
        logger.error(f"Error sending invite to user {user_id}: {e}")
        return False


async def kick_user_from_group(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int
) -> bool:
    """Kick user from private group."""
    if not config.PRIVATE_GROUP_ID:
        logger.error("PRIVATE_GROUP_ID not configured")
        return False
    
    try:
        await context.bot.ban_chat_member(
            chat_id=config.PRIVATE_GROUP_ID,
            user_id=user_id
        )
        # Unban so they can rejoin after new subscription
        await context.bot.unban_chat_member(
            chat_id=config.PRIVATE_GROUP_ID,
            user_id=user_id
        )
        logger.info(f"👢 Kicked user {user_id} from group")
        return True
    except TelegramError as e:
        logger.error(f"Error kicking user {user_id}: {e}")
        return False


async def notify_user_kicked(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int
) -> None:
    """Notify user that they were kicked due to expired subscription."""
    try:
        reply_markup = keyboards.get_expired_keyboard()
        await context.bot.send_message(
            chat_id=user_id,
            text=MESSAGES['user_kicked'],
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    except TelegramError as e:
        logger.error(f"Error notifying kicked user {user_id}: {e}")


async def notify_admin(
    context: ContextTypes.DEFAULT_TYPE,
    payment_data: dict,
    reason: str
) -> None:
    """Notify admin about payment issue."""
    if not config.ADMIN_ID:
        return
    
    try:
        message = MESSAGES['admin_notification'].format(
            username=payment_data.get('username', 'Unknown'),
            user_id=payment_data.get('user_id', 'Unknown'),
            payment_id=payment_data.get('payment_id', 'Unknown'),
            reason=reason
        )
        
        await context.bot.send_message(
            chat_id=config.ADMIN_ID,
            text=message,
            parse_mode='HTML'
        )
    except Exception as e:
        logger.error(f"Error notifying admin: {e}")


async def notify_admin_success(
    context: ContextTypes.DEFAULT_TYPE,
    payment_data: dict
) -> None:
    """Notify admin about successful payment."""
    if not config.ADMIN_ID:
        return
    
    try:
        message = MESSAGES['admin_payment_confirmed'].format(
            username=payment_data.get('username', 'Unknown'),
            user_id=payment_data.get('user_id', 'Unknown'),
            payment_id=payment_data.get('payment_id', 'Unknown')
        )
        
        await context.bot.send_message(
            chat_id=config.ADMIN_ID,
            text=message,
            parse_mode='HTML'
        )
    except Exception as e:
        logger.error(f"Error notifying admin: {e}")


async def notify_admin_user_kicked(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int,
    username: str
) -> None:
    """Notify admin that user was kicked."""
    if not config.ADMIN_ID:
        return
    
    try:
        message = MESSAGES['admin_user_kicked'].format(
            username=username,
            user_id=user_id
        )
        
        await context.bot.send_message(
            chat_id=config.ADMIN_ID,
            text=message,
            parse_mode='HTML'
        )
    except Exception as e:
        logger.error(f"Error notifying admin: {e}")


async def show_plan_selection(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show subscription plan selection."""
    reply_markup = keyboards.get_plan_selection_keyboard()
    
    await query.message.edit_text(
        MESSAGES['choose_plan'],
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def show_crypto_payment(
    query, 
    context: ContextTypes.DEFAULT_TYPE,
    plan_id: str
) -> None:
    """Show crypto payment details for selected plan."""
    user_id = query.from_user.id
    
    if payment.has_access(user_id):
        await query.answer("✅ У вас уже есть подписка!", show_alert=True)
        return
    
    plan = config.SUBSCRIPTION_PLANS.get(plan_id)
    if not plan:
        await query.answer("❌ План не найден", show_alert=True)
        return
    
    username = query.from_user.username or query.from_user.first_name
    payment_id = payment.create_payment(user_id, username, plan_id)
    
    # Store plan_id in context for later use
    context.user_data['current_plan'] = plan_id
    context.user_data['current_payment'] = payment_id
    
    message = MESSAGES['crypto_payment'].format(
        plan_name=plan['name'],
        amount=plan['price']
    )
    
    # Add wallet addresses
    for crypto_key, wallet_data in config.CRYPTO_WALLETS.items():
        crypto_name = crypto_key.replace('_', ' ')
        message += (
            f"<b>{crypto_name}</b> — {wallet_data['network']}\n"
            f"<code>{wallet_data['address']}</code>\n"
            f"✅ {wallet_data['description']}\n\n"
        )
    
    message += MESSAGES['crypto_warning'].format(payment_id=payment_id)
    
    reply_markup = keyboards.get_payment_keyboard(payment_id)
    
    await query.message.edit_text(
        message,
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def show_subscription_info(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show user's subscription info."""
    user_id = query.from_user.id
    
    sub = sub_service.get_user_subscription(user_id)
    
    if not sub:
        reply_markup = keyboards.get_expired_keyboard()
        await query.message.edit_text(
            MESSAGES['subscription_expired'],
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        return
    
    expires_at = sub['expires_at']
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    
    days_left = (expires_at - datetime.now()).days
    
    if days_left < 0:
        reply_markup = keyboards.get_expired_keyboard()
        await query.message.edit_text(
            MESSAGES['subscription_expired'],
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        return
    
    plan = config.SUBSCRIPTION_PLANS.get(sub['plan_id'], {})
    plan_name = plan.get('name', sub['plan_id'])
    
    reply_markup = keyboards.get_subscription_keyboard()
    await query.message.edit_text(
        MESSAGES['subscription_info'].format(
            plan_name=plan_name,
            expires_at=expires_at.strftime('%d.%m.%Y'),
            days_left=days_left
        ),
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def handle_get_invite(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle request for invite link."""
    user_id = query.from_user.id
    
    if not payment.has_access(user_id):
        await query.answer("❌ Нужна подписка!", show_alert=True)
        return
    
    await query.answer("Создаём ссылку...", show_alert=False)
    
    user_payment = payment.get_user_payment(user_id)
    if not user_payment:
        await query.answer("❌ Платёж не найден", show_alert=True)
        return
    
    existing = invite_service.get_user_active_invite(user_id)
    if existing:
        reply_markup = keyboards.get_invite_keyboard(existing['invite_link'])
        
        await query.message.edit_text(
            MESSAGES['invite_link_sent'].format(hours=config.INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        return
    
    invite_link = await create_one_time_invite(
        context, 
        user_id, 
        user_payment['payment_id']
    )
    
    if invite_link:
        reply_markup = keyboards.get_invite_keyboard(invite_link)
        
        await query.message.edit_text(
            MESSAGES['invite_link_sent'].format(hours=config.INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    else:
        reply_markup = keyboards.get_error_keyboard()
        
        await query.message.edit_text(
            MESSAGES['error_creating_invite'],
            reply_markup=reply_markup,
            parse_mode='HTML'
        )


async def handle_payment_confirmation(
    query, 
    payment_id: str, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle payment confirmation button click."""
    payment_data = payment.get_payment(payment_id)
    
    if not payment_data:
        await query.answer("❌ Платёж не найден", show_alert=True)
        return
    
    if payment_data['status'] == 'confirmed':
        await query.answer("✅ Платёж уже подтверждён!", show_alert=True)
        await send_invite_to_user(context, query.from_user.id, payment_id)
        return
    
    await query.answer("🔍 Проверяем блокчейн...", show_alert=False)
    
    result = await check_crypto_payment(payment_data)
    
    if result.get('found'):
        payment.confirm_payment(payment_id)
        
        # Create subscription
        plan_id = payment_data.get('plan_id', '1_month')
        username = payment_data.get('username', '')
        sub_service.create_subscription(
            user_id=query.from_user.id,
            username=username,
            plan_id=plan_id,
            payment_id=payment_id
        )
        
        invite_link = await create_one_time_invite(
            context, 
            query.from_user.id, 
            payment_id
        )
        
        if invite_link:
            reply_markup = keyboards.get_invite_keyboard(invite_link)
            
            await query.message.edit_text(
                MESSAGES['payment_confirmed'],
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
            
            payment.mark_payment_processed(payment_id)
            await notify_admin_success(context, payment_data)
            
            logger.info(f"✅ Payment {payment_id} confirmed, subscription created")
        else:
            reply_markup = keyboards.get_error_keyboard()
            
            await query.message.edit_text(
                MESSAGES['payment_confirmed_invite_error'],
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
        return
    
    if result.get('network_error'):
        reply_markup = keyboards.get_retry_keyboard(payment_id)
        
        await query.message.edit_text(
            MESSAGES['network_error'].format(
                payment_id=payment_id,
                admin_username=config.ADMIN_USERNAME
            ),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        
        await notify_admin(context, payment_data, "Network error during verification")
        return
    
    reply_markup = keyboards.get_retry_keyboard(payment_id)
    
    await query.message.edit_text(
        MESSAGES['transaction_not_found'].format(
            payment_id=payment_id,
            admin_username=config.ADMIN_USERNAME
        ),
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def button_callback(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle button callbacks."""
    query = update.callback_query
    await query.answer()
    
    if query.data == 'choose_plan':
        await show_plan_selection(query, context)
    
    elif query.data.startswith('select_plan_'):
        plan_id = query.data.replace('select_plan_', '')
        await show_crypto_payment(query, context, plan_id)
        
    elif query.data == 'get_invite':
        await handle_get_invite(query, context)
    
    elif query.data == 'my_subscription':
        await show_subscription_info(query, context)
        
    elif query.data.startswith('confirm_payment_'):
        payment_id = query.data.replace('confirm_payment_', '')
        await handle_payment_confirmation(query, payment_id, context)
        
    elif query.data == 'help':
        reply_markup = keyboards.get_help_keyboard()
        await query.message.edit_text(
            MESSAGES['help'],
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        
    elif query.data == 'back_to_start':
        user_id = query.from_user.id
        has_access = payment.has_access(user_id)
        
        if has_access:
            message = MESSAGES['welcome_access']
        else:
            message = MESSAGES['welcome_no_access']
        
        reply_markup = keyboards.get_welcome_keyboard(has_access)
        await query.message.edit_text(
            message,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
