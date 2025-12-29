# 🔐 Telegram Paywall Bot

> Monetize your private Telegram groups with automated crypto & card payments

A powerful Telegram bot that creates a paywall for your private group. Users pay via cryptocurrency (BTC, ETH, USDT) or bank card, and get instant access after automatic payment verification.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4.svg)
![Heroku](https://img.shields.io/badge/Deploy-Heroku-430098.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Features

| Feature | Description |
|---------|-------------|
| 💳 **Multi-Payment** | Accept crypto (BTC, ETH, USDT TRC20/ERC20) and card payments |
| 🔍 **Auto-Verify** | Automatic blockchain verification for crypto payments |
| ⚡ **Instant Access** | Users get group access immediately after confirmation |
| 🛡️ **Admin Panel** | Manual confirmation commands for card payments |
| 📊 **Payment Tracking** | Full history of all transactions |
| 🚀 **Heroku Ready** | One-click deployment to Heroku |

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Telegram Bot Token from [@BotFather](https://t.me/BotFather)
- Private Telegram group (bot must be admin)

### Local Installation

```bash
# Clone repository
git clone https://github.com/yourusername/telegram-paywall-bot.git
cd telegram-paywall-bot

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run bot
python bot.py
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | ✅ |
| `PRIVATE_GROUP_ID` | Group ID (e.g., `-1001234567890`) | ✅ |
| `ADMIN_ID` | Your Telegram ID for admin commands | ✅ |
| `USDT_TRC20_WALLET` | USDT TRC20 wallet address | ⬚ |
| `ETH_WALLET` | Ethereum wallet address | ⬚ |
| `BTC_WALLET` | Bitcoin wallet address | ⬚ |
| `ETHERSCAN_API_KEY` | For better ETH verification | ⬚ |

## ☁️ Deploy to Heroku

### One-Click Deploy

[![Deploy to Heroku](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy)

### Manual Deploy

```bash
# Login to Heroku
heroku login

# Create app
heroku create your-app-name

# Set environment variables
heroku config:set TELEGRAM_BOT_TOKEN=your_token
heroku config:set PRIVATE_GROUP_ID=-1001234567890
heroku config:set ADMIN_ID=your_id
heroku config:set USDT_TRC20_WALLET=your_wallet
heroku config:set ETH_WALLET=your_wallet
heroku config:set BTC_WALLET=your_wallet

# Deploy
git push heroku main

# Start worker
heroku ps:scale worker=1

# View logs
heroku logs --tail
```

## 📱 How It Works

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   User      │───▶│   /start    │───▶│   Payment   │───▶│   Access    │
│   starts    │    │   command   │    │   screen    │    │   granted   │
│   bot       │    │             │    │             │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                                            │
                                            ▼
                   ┌─────────────────────────────────────┐
                   │  Choose payment method:             │
                   │  💳 Card  │  ₿ BTC  │  Ξ ETH/USDT  │
                   └─────────────────────────────────────┘
                                            │
                         ┌──────────────────┴──────────────────┐
                         ▼                                     ▼
                   ┌───────────┐                        ┌───────────┐
                   │  Card     │                        │  Crypto   │
                   │  Admin    │                        │  Auto     │
                   │  confirms │                        │  verify   │
                   └───────────┘                        └───────────┘
```

## 🤖 Bot Commands

| Command | Description | Access |
|---------|-------------|--------|
| `/start` | Start bot, show payment options | Everyone |
| `/help` | Show help information | Everyone |
| `/confirm <id>` | Confirm card payment | Admin only |

## 📁 Project Structure

```
telegram-paywall-bot/
├── bot.py              # Main bot application
├── config.py           # Configuration & settings
├── payment.py          # Payment management
├── crypto_checker.py   # Blockchain verification
├── test_bot.py         # Unit tests
├── requirements.txt    # Python dependencies
├── Procfile            # Heroku worker config
├── runtime.txt         # Python version
├── app.json            # Heroku app manifest
└── README.md           # Documentation
```

## 🔒 Security

- ✅ Sensitive data in environment variables only
- ✅ Unique hashed payment IDs
- ✅ Admin-only confirmation commands
- ✅ No credentials in code

## 🧪 Testing

```bash
# Run tests
python -m pytest test_bot.py -v

# Or with unittest
python test_bot.py
```

## 📝 Configuration

Edit `config.py` to customize:

```python
# Set your price
ACCESS_PRICE = {
    'amount': 10.0,  # USD
    'currency': 'USD'
}
```

## 🔗 Getting IDs

### Bot Token
1. Message [@BotFather](https://t.me/BotFather)
2. Send `/newbot`
3. Follow instructions, copy token

### Group ID
1. Add bot to group as admin
2. Use [@userinfobot](https://t.me/userinfobot) or [@getidsbot](https://t.me/getidsbot)
3. ID format: `-1001234567890`

### Your Admin ID
1. Message [@userinfobot](https://t.me/userinfobot)
2. Copy your ID

## 📄 License

MIT License - free to use and modify.

---

<p align="center">
  <b>Built with ❤️ for Telegram communities</b>
</p>
