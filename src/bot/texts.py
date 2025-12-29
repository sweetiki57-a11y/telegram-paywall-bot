"""
Message templates for the bot.
All user-facing text is defined here for easy modification.
"""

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
    ),
    'error_creating_invite': (
        "⚠️ <b>Error creating invite link</b>\n\n"
        "Please contact admin for assistance."
    ),
    'payment_confirmed_invite_error': (
        "✅ Payment confirmed but error creating invite.\n"
        "Please contact admin."
    )
}

