"""
Callback query handlers for the bot.
Handles all inline button interactions.
"""
import logging
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.error import TelegramError

from src.core import config
from src.services import payment
from src.services import invite as invite_service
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
            member_limit=1,  # Only 1 person can use this link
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
        # Create new invite
        invite_link = await create_one_time_invite(context, user_id, payment_id)
    
    if not invite_link:
        logger.error(f"Failed to get/create invite for user {user_id}")
        return False
    
    # Send to user
    reply_markup = keyboards.get_invite_keyboard(invite_link)
    
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=MESSAGES['invite_link_sent'].format(hours=config.INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        
        # Mark payment as processed
        payment.mark_payment_processed(payment_id)
        
        return True
        
    except TelegramError as e:
        logger.error(f"Error sending invite to user {user_id}: {e}")
        return False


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


async def show_crypto_payment(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show crypto payment details."""
    user_id = query.from_user.id
    
    if payment.has_access(user_id):
        await query.answer("✅ You already have access!", show_alert=True)
        return
    
    username = query.from_user.username or query.from_user.first_name
    payment_id = payment.create_payment(user_id, username)
    
    message = MESSAGES['crypto_payment'].format(
        amount=config.ACCESS_PRICE['amount'],
        currency=config.ACCESS_PRICE['currency']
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


async def handle_get_invite(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle request for invite link."""
    user_id = query.from_user.id
    
    if not payment.has_access(user_id):
        await query.answer("❌ You need to pay first!", show_alert=True)
        return
    
    await query.answer("Creating your invite link...", show_alert=False)
    
    # Get user's payment
    user_payment = payment.get_user_payment(user_id)
    if not user_payment:
        await query.answer("❌ Payment not found", show_alert=True)
        return
    
    # Check for existing active invite
    existing = invite_service.get_user_active_invite(user_id)
    if existing:
        reply_markup = keyboards.get_invite_keyboard(existing['invite_link'])
        
        await query.message.edit_text(
            MESSAGES['invite_link_sent'].format(hours=config.INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        return
    
    # Create new invite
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
        # Error creating invite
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
        await query.answer("❌ Payment not found", show_alert=True)
        return
    
    if payment_data['status'] == 'confirmed':
        await query.answer("✅ Payment already confirmed!", show_alert=True)
        # Send invite link
        await send_invite_to_user(context, query.from_user.id, payment_id)
        return
    
    await query.answer("🔍 Checking blockchain...", show_alert=False)
    
    # Check payment on blockchain
    result = await check_crypto_payment(payment_data)
    
    if result.get('found'):
        # Payment found - confirm
        payment.confirm_payment(payment_id)
        
        # Create and send invite link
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
            
            # Mark as processed
            payment.mark_payment_processed(payment_id)
            
            # Notify admin
            await notify_admin_success(context, payment_data)
            
            logger.info(f"✅ Payment {payment_id} confirmed, invite sent")
        else:
            # Invite creation failed
            reply_markup = keyboards.get_error_keyboard()
            
            await query.message.edit_text(
                MESSAGES['payment_confirmed_invite_error'],
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
        return
    
    # Handle network error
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
        
        # Notify admin about network error
        await notify_admin(context, payment_data, "Network error during verification")
        return
    
    # Transaction not found yet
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
    
    if query.data == 'pay_crypto':
        await show_crypto_payment(query, context)
        
    elif query.data == 'get_invite':
        await handle_get_invite(query, context)
        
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
            message = MESSAGES['welcome_no_access'].format(
                amount=config.ACCESS_PRICE['amount'],
                currency=config.ACCESS_PRICE['currency']
            )
        
        reply_markup = keyboards.get_welcome_keyboard(has_access)
        await query.message.edit_text(
            message,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )

