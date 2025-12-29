"""
Telegram Paywall Bot.
Provides one-time invite links to private group after crypto payment.
"""
import os
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler, 
    filters, 
    ContextTypes
)
from telegram.error import TelegramError

import config
import payment
import crypto_checker

load_dotenv()

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token from environment
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Invite link validity period (hours)
INVITE_LINK_HOURS = 24


def get_admin_contact() -> str:
    """Get admin contact link."""
    if config.ADMIN_USERNAME:
        return f"https://t.me/{config.ADMIN_USERNAME}"
    return ""


# Message templates
MESSAGES = {
    'welcome_access': (
        "✨ <b>Welcome back!</b> ✨\n\n"
        "You already have access to the private group.\n\n"
        "Click the button below to get your invite link."
    ),
    'welcome_no_access': (
        "🔐 <b>Welcome!</b> 🔐\n\n"
        "To access the private group, you need to pay for a subscription.\n\n"
        "💰 <b>Price:</b> ${amount:.2f} {currency}\n\n"
        "💎 <b>Payment method:</b> Cryptocurrency (BTC, ETH, USDT)"
    ),
    'help': (
        "📖 <b>Bot Help</b>\n\n"
        "🔹 <b>How to get access:</b>\n"
        "1. Click 'Pay with Crypto'\n"
        "2. Send payment to one of the wallet addresses\n"
        "3. Click 'I've paid' button\n"
        "4. Wait for automatic blockchain verification\n"
        "5. Receive your one-time invite link\n\n"
        "🔹 <b>Supported cryptocurrencies:</b>\n"
        "• ₿ Bitcoin (BTC)\n"
        "• Ξ Ethereum (ETH)\n"
        "• 💵 USDT (TRC20 / ERC20)\n\n"
        "⚠️ <b>Important:</b>\n"
        "• Invite links are one-time use only\n"
        "• Links expire after 24 hours\n"
        "• Contact admin if you have issues"
    ),
    'crypto_payment': (
        "₿ <b>Cryptocurrency Payment</b>\n\n"
        "💰 <b>Amount:</b> ${amount:.2f} {currency}\n\n"
        "📝 <b>Send payment to one of these addresses:</b>\n\n"
    ),
    'crypto_warning': (
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "⚠️ <b>IMPORTANT - Choose correct network!</b>\n"
        "• USDT TRC20 → First address (TRON)\n"
        "• USDT ERC20 / ETH → Second address (Ethereum)\n"
        "• BTC → Third address (Bitcoin)\n\n"
        "❌ Wrong network = lost funds!\n\n"
        "⏱ After payment, click 'I've paid'\n"
        "🔍 Auto-verification takes 2-5 minutes"
    ),
    'payment_confirmed': (
        "✅ <b>Payment confirmed!</b>\n\n"
        "Your payment was verified on blockchain.\n\n"
        "🔗 <b>Here's your one-time invite link:</b>\n"
        "This link can only be used once and expires in 24 hours.\n\n"
        "Click the button below to join the group!"
    ),
    'invite_link_sent': (
        "🔗 <b>Your Invite Link</b>\n\n"
        "⚠️ <b>Important:</b>\n"
        "• This link works only ONCE\n"
        "• Expires in {hours} hours\n"
        "• Don't share it with anyone!\n\n"
        "Click the button to join:"
    ),
    'invite_already_used': (
        "⚠️ <b>Link already used</b>\n\n"
        "Your invite link has already been used.\n\n"
        "If you haven't joined the group yet, contact admin:\n"
        "👤 @{admin_username}"
    ),
    'waiting_confirmation': (
        "⏳ <b>Checking payment...</b>\n\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "🔍 Scanning blockchain for your transaction...\n"
        "This usually takes 2-5 minutes.\n\n"
        "You'll receive your invite link once confirmed."
    ),
    'network_error': (
        "⚠️ <b>Verification Error</b>\n\n"
        "We couldn't verify your payment due to a network error.\n\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "Please contact admin for manual verification:\n"
        "👤 @{admin_username}\n\n"
        "Provide your Payment ID and transaction hash."
    ),
    'transaction_not_found': (
        "🔍 <b>Transaction not found yet</b>\n\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "If you've already sent the payment:\n"
        "• Wait a few more minutes for blockchain confirmation\n"
        "• Check that you used the correct network\n"
        "• Verify the payment amount is correct\n\n"
        "Still having issues? Contact admin:\n"
        "👤 @{admin_username}"
    ),
    'already_has_access': "✅ You already have access! Click 'Get Invite Link' to get your link.",
    'message_response': (
        "💬 Thanks for your message!\n\n"
        "Use the buttons below for navigation."
    ),
    'admin_notification': (
        "🔔 <b>Payment needs manual check</b>\n\n"
        "👤 <b>User:</b> @{username}\n"
        "🆔 <b>ID:</b> {user_id}\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n"
        "⚠️ <b>Reason:</b> {reason}\n\n"
        "To confirm: /confirm {payment_id}"
    ),
    'admin_payment_confirmed': (
        "✅ <b>Payment auto-confirmed</b>\n\n"
        "👤 <b>User:</b> @{username}\n"
        "🆔 <b>ID:</b> {user_id}\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n"
        "🔗 Invite link sent to user"
    )
}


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
        expire_date = datetime.now() + timedelta(hours=INVITE_LINK_HOURS)
        
        # Create invite link with member_limit=1 (one-time use)
        invite = await context.bot.create_chat_invite_link(
            chat_id=config.PRIVATE_GROUP_ID,
            member_limit=1,  # Only 1 person can use this link
            expire_date=expire_date,
            name=f"User_{user_id}_{payment_id[:6]}"
        )
        
        # Save to database
        payment.save_invite_link(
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
    existing_invite = payment.get_user_active_invite(user_id)
    if existing_invite:
        invite_link = existing_invite['invite_link']
    else:
        # Create new invite
        invite_link = await create_one_time_invite(context, user_id, payment_id)
    
    if not invite_link:
        logger.error(f"Failed to get/create invite for user {user_id}")
        return False
    
    # Send to user
    keyboard = [[
        InlineKeyboardButton("🔗 Join Group", url=invite_link)
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=MESSAGES['invite_link_sent'].format(hours=INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        
        # Mark payment as processed
        payment.mark_payment_processed(payment_id)
        
        return True
        
    except TelegramError as e:
        logger.error(f"Error sending invite to user {user_id}: {e}")
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user_id = update.effective_user.id
    has_access = payment.has_access(user_id)
    
    if has_access:
        message = MESSAGES['welcome_access']
        keyboard = [
            [InlineKeyboardButton("🔗 Get Invite Link", callback_data='get_invite')],
            [InlineKeyboardButton("ℹ️ Help", callback_data='help')],
        ]
    else:
        message = MESSAGES['welcome_no_access'].format(
            amount=config.ACCESS_PRICE['amount'],
            currency=config.ACCESS_PRICE['currency']
        )
        keyboard = [
            [InlineKeyboardButton("₿ Pay with Crypto", callback_data='pay_crypto')],
            [InlineKeyboardButton("ℹ️ Help", callback_data='help')],
        ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        message,
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    keyboard = [
        [InlineKeyboardButton("🔙 Back", callback_data='back_to_start')],
        [InlineKeyboardButton("₿ Pay with Crypto", callback_data='pay_crypto')],
    ]
    
    if config.ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        MESSAGES['help'],
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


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
    
    keyboard = [
        [InlineKeyboardButton(
            "✅ I've paid", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
    ]
    
    if config.ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Back", callback_data='back_to_start')
    ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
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
    existing = payment.get_user_active_invite(user_id)
    if existing:
        keyboard = [[
            InlineKeyboardButton("🔗 Join Group", url=existing['invite_link'])
        ]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.message.edit_text(
            MESSAGES['invite_link_sent'].format(hours=INVITE_LINK_HOURS),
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
        keyboard = [[
            InlineKeyboardButton("🔗 Join Group", url=invite_link)
        ]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.message.edit_text(
            MESSAGES['invite_link_sent'].format(hours=INVITE_LINK_HOURS),
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    else:
        # Error creating invite
        keyboard = []
        if config.ADMIN_USERNAME:
            keyboard.append([
                InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
            ])
        keyboard.append([
            InlineKeyboardButton("🔙 Back", callback_data='back_to_start')
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.message.edit_text(
            "⚠️ <b>Error creating invite link</b>\n\n"
            "Please contact admin for assistance.",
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
    result = await crypto_checker.check_crypto_payment(payment_data)
    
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
            keyboard = [[
                InlineKeyboardButton("🔗 Join Group", url=invite_link)
            ]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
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
            keyboard = []
            if config.ADMIN_USERNAME:
                keyboard.append([
                    InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
                ])
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.message.edit_text(
                "✅ Payment confirmed but error creating invite.\n"
                "Please contact admin.",
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
        return
    
    # Handle network error
    if result.get('network_error'):
        keyboard = [
            [InlineKeyboardButton(
                "🔄 Try again", 
                callback_data=f'confirm_payment_{payment_id}'
            )],
        ]
        
        if config.ADMIN_USERNAME:
            keyboard.append([
                InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
            ])
        
        keyboard.append([
            InlineKeyboardButton("🔙 Main menu", callback_data='back_to_start')
        ])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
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
    keyboard = [
        [InlineKeyboardButton(
            "🔄 Check again", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
    ]
    
    if config.ADMIN_USERNAME:
        keyboard.append([
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    keyboard.append([
        InlineKeyboardButton("🔙 Main menu", callback_data='back_to_start')
    ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        MESSAGES['transaction_not_found'].format(
            payment_id=payment_id,
            admin_username=config.ADMIN_USERNAME
        ),
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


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
    
    pay_stats = payment.get_payment_stats()
    inv_stats = payment.get_invite_stats()
    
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


async def auto_check_payments(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Automatic payment checking job."""
    try:
        # Check blockchain for pending payments
        stats = await crypto_checker.check_pending_payments()
        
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
        payment.cleanup_expired()
                
    except Exception as e:
        logger.error(f"Error in auto payment check: {e}")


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
        keyboard = [
            [InlineKeyboardButton("🔙 Back", callback_data='back_to_start')],
            [InlineKeyboardButton("₿ Pay with Crypto", callback_data='pay_crypto')],
        ]
        
        if config.ADMIN_USERNAME:
            keyboard.append([
                InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
            ])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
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
            keyboard = [
                [InlineKeyboardButton("🔗 Get Invite Link", callback_data='get_invite')],
                [InlineKeyboardButton("ℹ️ Help", callback_data='help')],
            ]
        else:
            message = MESSAGES['welcome_no_access'].format(
                amount=config.ACCESS_PRICE['amount'],
                currency=config.ACCESS_PRICE['currency']
            )
            keyboard = [
                [InlineKeyboardButton("₿ Pay with Crypto", callback_data='pay_crypto')],
                [InlineKeyboardButton("ℹ️ Help", callback_data='help')],
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(
            message,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )


async def handle_message(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle text messages."""
    user_id = update.effective_user.id
    has_access = payment.has_access(user_id)
    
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
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        MESSAGES['message_response'],
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def post_init(application) -> None:
    """Initialize database on startup."""
    payment.init()
    logger.info("✅ Payment system initialized")


def main() -> None:
    """Main function to start the bot."""
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment!")
        logger.error("Create a .env file and add TELEGRAM_BOT_TOKEN=your_token")
        return
    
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
    
    logger.info("Bot started...")
    logger.info("🔍 Auto payment verification active!")
    logger.info("🔗 One-time invite links enabled!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
