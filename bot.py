"""
Telegram Payment Bot.
Provides access to private group after payment confirmation.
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
        "Choose payment method:"
    ),
    'help': (
        "📖 <b>Bot Help</b>\n\n"
        "🔹 <b>How to get access:</b>\n"
        "1. Choose a payment method\n"
        "2. Follow the instructions\n"
        "3. After payment confirmation, you'll get access\n\n"
        "🔹 <b>Payment methods:</b>\n"
        "• 💳 Bank card\n"
        "• ₿ Cryptocurrency (BTC, ETH, USDT)\n\n"
        "❓ If you have questions, contact the administrator."
    ),
    'payment_methods': (
        "💳 <b>Choose payment method</b>\n\n"
        "💰 <b>Price:</b> ${amount:.2f} {currency}\n\n"
        "Available methods:"
    ),
    'crypto_payment': (
        "₿ <b>Cryptocurrency Payment</b>\n\n"
        "💰 <b>Amount:</b> ${amount:.2f} {currency}\n\n"
        "📝 <b>Payment details:</b>\n\n"
    ),
    'crypto_warning': (
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "⚠️ <b>VERY IMPORTANT:</b>\n"
        "• Choose the correct network when sending!\n"
        "• USDT → TRC20 → first address\n"
        "• USDT → ERC20 → second address (ETH)\n"
        "• BTC → Bitcoin → third address\n"
        "• ❌ Wrong network = lost funds!\n\n"
        "⏱ After payment, send a transaction screenshot\n"
        "⏱ Confirmation takes 5-15 minutes"
    ),
    'card_payment': (
        "💳 <b>Bank Card Payment</b>\n\n"
        "💰 <b>Amount:</b> ${amount:.2f} {currency}\n\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "📝 <b>Instructions:</b>\n"
        "1. Pay using the details below\n"
        "2. Send a payment confirmation screenshot\n"
        "3. Wait for admin confirmation\n\n"
        "💳 <b>Payment details:</b>\n"
        "Bank: Your Bank\n"
        "Card: <code>1234 5678 9012 3456</code>\n"
        "Recipient: John Doe\n\n"
        "📸 <b>After payment:</b>\n"
        "Send the confirmation screenshot to this chat."
    ),
    'payment_confirmed': (
        "✅ <b>Payment confirmed!</b>\n\n"
        "Your payment was verified and confirmed.\n"
        "Access to the private group granted!\n\n"
        "Check your messages or use /start"
    ),
    'waiting_confirmation': (
        "⏳ <b>Waiting for confirmation</b>\n\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
    ),
    'crypto_checking': (
        "🔍 Checking payment on blockchain...\n"
        "If the transaction was sent, it will be confirmed automatically "
        "within 2-5 minutes.\n\n"
    ),
    'card_checking': (
        "Your payment has been sent for verification.\n"
        "Usually takes 5-15 minutes.\n\n"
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
        "🔔 <b>New card payment</b>\n\n"
        "👤 <b>User:</b> @{username}\n"
        "🆔 <b>ID:</b> {user_id}\n"
        "📋 <b>Payment ID:</b> <code>{payment_id}</code>\n\n"
        "To confirm use:\n/confirm {payment_id}"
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
            [InlineKeyboardButton("💳 Card payment", callback_data='pay_card')],
            [InlineKeyboardButton("₿ Cryptocurrency", callback_data='pay_crypto')],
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
        [InlineKeyboardButton("💳 Pay", callback_data='pay_methods')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        MESSAGES['help'],
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def show_payment_methods(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show available payment methods."""
    user_id = update.effective_user.id
    
    if payment.has_access(user_id):
        await update.message.reply_text(
            MESSAGES['already_has_access'],
            parse_mode='HTML'
        )
        return
    
    message = MESSAGES['payment_methods'].format(
        amount=config.ACCESS_PRICE['amount'],
        currency=config.ACCESS_PRICE['currency']
    )
    
    keyboard = [
        [InlineKeyboardButton("💳 Bank card", callback_data='pay_card')],
        [InlineKeyboardButton("₿ Cryptocurrency", callback_data='pay_crypto')],
        [InlineKeyboardButton("🔙 Back", callback_data='back_to_start')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text(
            message,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    else:
        query = update.callback_query
        await query.message.edit_text(
            message,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )


async def show_crypto_payment(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show crypto payment details."""
    user_id = query.from_user.id
    username = query.from_user.username or query.from_user.first_name
    
    payment_id = payment.create_payment(user_id, username, 'crypto')
    
    message = MESSAGES['crypto_payment'].format(
        amount=config.ACCESS_PRICE['amount'],
        currency=config.ACCESS_PRICE['currency']
    )
    
    # Add wallet addresses
    wallet_info = {
        'USDT_TRC20': config.CRYPTO_WALLETS['USDT_TRC20'],
        'ETH': config.CRYPTO_WALLETS['ETH'],
        'BTC': config.CRYPTO_WALLETS['BTC']
    }
    
    for crypto_key, wallet_data in wallet_info.items():
        crypto_name = crypto_key.replace('_', ' ')
        message += (
            f"<b>{crypto_name}</b> — network {wallet_data['network']}\n"
            f"<code>{wallet_data['address']}</code>\n"
            f"✅ {wallet_data['description']}\n\n"
        )
    
    message += MESSAGES['crypto_warning'].format(payment_id=payment_id)
    
    keyboard = [
        [InlineKeyboardButton(
            "✅ I've paid", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
        [InlineKeyboardButton("🔙 Back", callback_data='pay_methods')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        message,
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def show_card_payment(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show card payment details."""
    user_id = query.from_user.id
    username = query.from_user.username or query.from_user.first_name
    
    payment_id = payment.create_payment(user_id, username, 'card')
    
    message = MESSAGES['card_payment'].format(
        amount=config.ACCESS_PRICE['amount'],
        currency=config.ACCESS_PRICE['currency'],
        payment_id=payment_id
    )
    
    keyboard = [
        [InlineKeyboardButton(
            "✅ I've paid", 
            callback_data=f'confirm_payment_{payment_id}'
        )],
        [InlineKeyboardButton("🔙 Back", callback_data='pay_methods')],
    ]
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
    
    # For crypto payments - automatic check
    if payment_data['payment_method'] == 'crypto':
        await query.answer("🔍 Checking payment on blockchain...", show_alert=False)
        
        is_confirmed = await crypto_checker.check_crypto_payment(payment_data)
        
        if is_confirmed:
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
            
            logger.info(f"✅ Payment {payment_id} auto-confirmed!")
            return
    
    # For card or if crypto not found - waiting
    message = MESSAGES['waiting_confirmation'].format(payment_id=payment_id)
    
    if payment_data['payment_method'] == 'crypto':
        message += MESSAGES['crypto_checking']
    else:
        message += MESSAGES['card_checking']
    
    message += "You'll receive a notification when access is granted."
    
    keyboard = [
        [InlineKeyboardButton("🔙 Main menu", callback_data='back_to_start')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text(
        message,
        reply_markup=reply_markup,
        parse_mode='HTML'
    )
    
    # Notify admin only for card payments
    if payment_data['payment_method'] == 'card' and config.ADMIN_ID:
        try:
            admin_message = MESSAGES['admin_notification'].format(
                username=query.from_user.username or query.from_user.first_name,
                user_id=query.from_user.id,
                payment_id=payment_id
            )
            await context.bot.send_message(
                chat_id=config.ADMIN_ID,
                text=admin_message,
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Error sending admin notification: {e}")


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
    """Admin command to confirm payment."""
    user_id = update.effective_user.id
    
    if str(user_id) != config.ADMIN_ID and config.ADMIN_ID:
        await update.message.reply_text(
            "❌ You don't have permission for this command."
        )
        return
    
    if not context.args:
        await update.message.reply_text(
            "Usage: /confirm <payment_id>\n\n"
            "Example: /confirm abc123def456\n\n"
            "Note: Crypto payments are confirmed automatically!"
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


async def auto_check_payments(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Automatic payment checking job."""
    try:
        await crypto_checker.check_pending_payments()
        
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
    
    if query.data == 'pay_methods':
        await show_payment_methods(update, context)
        
    elif query.data == 'pay_crypto':
        await show_crypto_payment(query, context)
        
    elif query.data == 'pay_card':
        await show_card_payment(query, context)
        
    elif query.data.startswith('confirm_payment_'):
        payment_id = query.data.replace('confirm_payment_', '')
        await handle_payment_confirmation(query, payment_id, context)
        
    elif query.data == 'help':
        keyboard = [
            [InlineKeyboardButton("🔙 Back", callback_data='back_to_start')],
            [InlineKeyboardButton("💳 Pay", callback_data='pay_methods')],
        ]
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
                [InlineKeyboardButton(
                    "💳 Card payment", 
                    callback_data='pay_card'
                )],
                [InlineKeyboardButton(
                    "₿ Cryptocurrency", 
                    callback_data='pay_crypto'
                )],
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
            [InlineKeyboardButton("💳 Pay for access", callback_data='pay_methods')],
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
