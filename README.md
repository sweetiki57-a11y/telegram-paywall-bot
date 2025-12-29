# Telegram Payment Bot

A Telegram bot that provides access to a private group after payment confirmation. Supports cryptocurrency (BTC, ETH, USDT) and card payments.

## Features

- 💳 Bank card payment support
- ₿ Cryptocurrency payments (BTC, ETH, USDT TRC20/ERC20)
- 🔐 Automatic group access after payment confirmation
- 📋 Payment tracking system
- 🔍 Auto-verification of crypto payments via blockchain APIs
- 👨‍💼 Admin commands for manual payment confirmation

## Quick Start

### Prerequisites

- Python 3.11+
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- A private Telegram group where the bot is admin

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/telegram-payment-bot.git
cd telegram-payment-bot
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables:**
```bash
cp .env.example .env
```

Edit `.env` with your settings:
- `TELEGRAM_BOT_TOKEN` - Your bot token from BotFather
- `PRIVATE_GROUP_ID` - Your private group ID
- `ADMIN_ID` - Your Telegram user ID
- Wallet addresses for each cryptocurrency

4. **Run the bot:**
```bash
python bot.py
```

## Configuration

### Getting Your Bot Token

1. Open Telegram and find [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow instructions
3. Copy the token and add it to `.env`

### Getting Group ID

1. Add the bot to your group as admin
2. Use [@userinfobot](https://t.me/userinfobot) or [@getidsbot](https://t.me/getidsbot)
3. The ID looks like `-1001234567890`

### Getting Your Admin ID

1. Use [@userinfobot](https://t.me/userinfobot)
2. Send any message to get your ID
3. Add it to `.env` as `ADMIN_ID`

## Deployment to Heroku

### One-Click Deploy

[![Deploy](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy)

### Manual Deploy

1. **Install Heroku CLI:**
```bash
brew install heroku/brew/heroku  # macOS
```

2. **Login to Heroku:**
```bash
heroku login
```

3. **Create app and deploy:**
```bash
heroku create your-app-name
git push heroku main
```

4. **Set environment variables:**
```bash
heroku config:set TELEGRAM_BOT_TOKEN=your_token
heroku config:set PRIVATE_GROUP_ID=-1001234567890
heroku config:set ADMIN_ID=123456789
heroku config:set USDT_TRC20_WALLET=your_wallet
heroku config:set ETH_WALLET=your_wallet
heroku config:set BTC_WALLET=your_wallet
```

5. **Scale the worker:**
```bash
heroku ps:scale worker=1
```

6. **Check logs:**
```bash
heroku logs --tail
```

## Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Start the bot and show payment options |
| `/help` | Show help information |
| `/confirm <payment_id>` | Confirm payment (admin only) |

## Project Structure

```
telegram-payment-bot/
├── bot.py              # Main bot application
├── config.py           # Configuration settings
├── payment.py          # Payment management module
├── crypto_checker.py   # Blockchain verification module
├── test_bot.py         # Unit tests
├── requirements.txt    # Python dependencies
├── Procfile            # Heroku process file
├── runtime.txt         # Python version for Heroku
├── .env.example        # Environment variables template
└── README.md           # This file
```

## How It Works

1. User starts the bot with `/start`
2. User chooses payment method (crypto or card)
3. Bot displays payment details and unique payment ID
4. User makes payment and clicks "I've paid"
5. For crypto: Bot automatically checks blockchain for transaction
6. For card: Admin receives notification and confirms manually
7. User is automatically added to the private group

## Auto-Verification

The bot automatically checks pending crypto payments every 2 minutes:
- **TRON (TRC20)**: Via TronGrid API
- **Ethereum (ERC20)**: Via Etherscan API
- **Bitcoin**: Via Blockchain.info API

## Security

- All sensitive data stored in environment variables
- Payment IDs are unique and hashed
- Admin commands require correct user ID
- Payments are tracked in `payments.json`

## Testing

Run the test suite:
```bash
python -m pytest test_bot.py -v
```

Or with unittest:
```bash
python test_bot.py
```

## License

MIT License - feel free to use and modify.

## Support

If you encounter issues:
1. Check your bot token is correct
2. Ensure bot is admin in the group
3. Verify group ID format
4. Check Heroku logs: `heroku logs --tail`
