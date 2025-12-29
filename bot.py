"""
Telegram Paywall Bot.
Provides access to private group after crypto payment confirmation.
"""
import os
import logging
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


def get_group_link(group_id: str) -> str:
    """Generate group invite link."""
    if not group_id:
        return ""
    
    if group_id.startswith('@'):
        return f"https://t.me/{group_id.replace('@', '')}"
    
    group_id_clean = str(group_id).replace('-100', '').replace('@', '')
    return f"https://t.me/c/{group_id_clean}"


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
        "Choose an action:"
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
        "4. Wait for automatic blockchain verification\n\n"
        "🔹 <b>Supported cryptocurrencies:</b>\n"
        "• ₿ Bitcoin (BTC)\n"
        "• Ξ Ethereum (ETH)\n"
        "• 💵 USDT (TRC20 / ERC20)\n\n"
        "⚠️ <b>Having issues?</b>\n"
        "If payment verification fails, contact admin for manual confirmation."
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
        "Your payment was verified on blockchain.\n"
        "Access to the private group granted!\n\n"
        "Click the button below to join."
    ),
    'waiting_confirmation': (
        "⏳ <b>Checking payment...</b>\n\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "🔍 Scanning blockchain for your transaction...\n"
        "This usually takes 2-5 minutes.\n\n"
        "You'll receive a notification when access is granted."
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
    'access_granted': (
        "✅ <b>Payment confirmed!</b>\n\n"
        "🔗 <b>Group link:</b> {link}\n\n"
        "Click the link to join the group."
    ),
    'already_has_access': "✅ You already have access to the group!",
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
    )
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user_id = update.effective_user.id
    has_access = payment.has_access(user_id)
    
    if has_access:
        message = MESSAGES['welcome_access']
        keyboard = [
            [InlineKeyboardButton(
                "🔗 Go to group", 
                url=get_group_link(config.PRIVATE_GROUP_ID)
            )],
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
        [InlineKeyboardButton("🔙 Back", callback_data='back_to_start')],
    ]
    
    if config.ADMIN_USERNAME:
        keyboard.insert(1, [
            InlineKeyboardButton("👤 Contact Admin", url=get_admin_contact())
        ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        message,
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
        await add_user_to_group(query.from_user.id, context)
        return
    
    await query.answer("🔍 Checking blockchain...", show_alert=False)
    
    # Check payment on blockchain
    result = await crypto_checker.check_crypto_payment(payment_data)
    
    if result.get('found'):
        # Payment found - confirm
        payment.confirm_payment(payment_id)
        await add_user_to_group(query.from_user.id, context)
        
        keyboard = [
            [InlineKeyboardButton(
                "🔗 Go to group", 
                url=get_group_link(config.PRIVATE_GROUP_ID)
            )],
            [InlineKeyboardButton("🔙 Main menu", callback_data='back_to_start')],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.message.edit_text(
            MESSAGES['payment_confirmed'],
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
        
        logger.info(f"✅ Payment {payment_id} confirmed via {result.get('network')}")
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
        await notify_admin(
            context, 
            payment_data, 
            "Network error during verification"
        )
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


async def add_user_to_group(
    user_id: int, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Add user to private group."""
    if not config.PRIVATE_GROUP_ID:
        logger.warning("PRIVATE_GROUP_ID not configured")
        return
    
    try:
        group_id = config.PRIVATE_GROUP_ID.replace('@', '')
        
        await context.bot.add_chat_member(
            chat_id=group_id,
            user_id=user_id
        )
        
        logger.info(f"User {user_id} added to group {group_id}")
        
    except TelegramError as e:
        logger.error(f"Error adding user to group: {e}")
        # Send invite link if auto-add fails
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=MESSAGES['access_granted'].format(
                    link=get_group_link(config.PRIVATE_GROUP_ID)
                ),
                parse_mode='HTML'
            )
        except Exception as e2:
            logger.error(f"Error sending invite link: {e2}")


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
        
        await add_user_to_group(payment_data['user_id'], context)
        
        try:
            await context.bot.send_message(
                chat_id=payment_data['user_id'],
                text=MESSAGES['payment_confirmed'],
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Error notifying user: {e}")
        
        await update.message.reply_text(
            f"✅ Payment {payment_id} confirmed. User added to group."
        )
    else:
        await update.message.reply_text(f"❌ Payment {payment_id} not found.")


async def stats_command(
    update: Update, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Admin command to view payment statistics."""
    user_id = update.effective_user.id
    
    if str(user_id) != config.ADMIN_ID and config.ADMIN_ID:
        await update.message.reply_text(
            "❌ You don't have permission for this command."
        )
        return
    
    stats = payment.get_payment_stats()
    
    message = (
        "📊 <b>Payment Statistics</b>\n\n"
        f"📦 Total payments: {stats['total']}\n"
        f"⏳ Pending: {stats['pending']}\n"
        f"✅ Confirmed: {stats['confirmed']}\n"
        f"❌ Rejected: {stats['rejected']}"
    )
    
    await update.message.reply_text(message, parse_mode='HTML')


async def auto_check_payments(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Automatic payment checking job."""
    try:
        stats = await crypto_checker.check_pending_payments()
        
        if stats['confirmed'] > 0:
            logger.info(f"Auto-confirmed {stats['confirmed']} payments")
        
        payments_data = payment.load_payments()
        confirmed_payments = [
            p for p in payments_data.values()
            if p['status'] == 'confirmed' and 'processed' not in p
        ]
        
        for payment_data in confirmed_payments:
            try:
                await add_user_to_group(payment_data['user_id'], context)
                
                try:
                    await context.bot.send_message(
                        chat_id=payment_data['user_id'],
                        text=MESSAGES['payment_confirmed'],
                        parse_mode='HTML'
                    )
                except Exception as e:
                    logger.error(f"Error notifying user: {e}")
                
                payments_data[payment_data['payment_id']]['processed'] = True
                payment.save_payments(payments_data)
                
                logger.info(
                    f"✅ User {payment_data['user_id']} auto-added to group"
                )
                
            except Exception as e:
                logger.error(
                    f"Error processing payment {payment_data['payment_id']}: {e}"
                )
                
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
                [InlineKeyboardButton(
                    "🔗 Go to group", 
                    url=get_group_link(config.PRIVATE_GROUP_ID)
                )],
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
            [InlineKeyboardButton(
                "🔗 Go to group", 
                url=get_group_link(config.PRIVATE_GROUP_ID)
            )],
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


def main() -> None:
    """Main function to start the bot."""
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment!")
        logger.error("Create a .env file and add TELEGRAM_BOT_TOKEN=your_token")
        return
    
    application = Application.builder().token(BOT_TOKEN).build()
    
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
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
