# 🔐 Telegram Paywall Bot

> Monetize your private Telegram groups with automated crypto payments and one-time invite links

A powerful Telegram bot that creates a paywall for your private group. Users pay via cryptocurrency (BTC, ETH, USDT) and get a **one-time invite link** after automatic blockchain verification.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791.svg)
![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4.svg)
![Heroku](https://img.shields.io/badge/Deploy-Heroku-430098.svg)

## ✨ Features

| Feature | Description |
|---------|-------------|
| ₿ **Crypto Payments** | Accept BTC, ETH, USDT (TRC20/ERC20) |
| 🔍 **Auto-Verify** | Automatic blockchain verification |
| 🔗 **One-Time Links** | Invite links work only once |
| ⏰ **Link Expiry** | Links expire after 24 hours |
| 🗄️ **PostgreSQL** | Persistent data storage |
| ⚠️ **Error Handling** | Network errors redirect to admin |

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL database (Heroku provides free)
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

# Run bot (uses JSON storage locally if no DATABASE_URL)
python main.py
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | ✅ |
| `PRIVATE_GROUP_ID` | Group ID (e.g., `-1001234567890`) | ✅ |
| `ADMIN_ID` | Your Telegram ID for admin commands | ✅ |
| `ADMIN_USERNAME` | Admin username for support contact | ✅ |
| `DATABASE_URL` | PostgreSQL connection string | ✅ (Heroku) |
| `USDT_TRC20_WALLET` | USDT TRC20 wallet address | ⬚ |
| `ETH_WALLET` | Ethereum wallet address | ⬚ |
| `BTC_WALLET` | Bitcoin wallet address | ⬚ |
| `INVITE_LINK_HOURS` | Link validity period (default: 24) | ⬚ |

## ☁️ Deploy to Heroku

### One-Click Deploy

[![Deploy to Heroku](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy)

### Manual Deploy

```bash
# Login to Heroku
heroku login

# Create app
heroku create your-app-name

# Add PostgreSQL database (FREE)
heroku addons:create heroku-postgresql:essential-0

# Set environment variables
heroku config:set TELEGRAM_BOT_TOKEN=your_token
heroku config:set PRIVATE_GROUP_ID=-1001234567890
heroku config:set ADMIN_ID=your_id
heroku config:set ADMIN_USERNAME=your_username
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
│   User      │───▶│   Crypto    │───▶│  Blockchain │───▶│  One-Time   │
│   pays      │    │   payment   │    │  verified   │    │  invite     │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                                                               │
                                                               ▼
                                            ┌──────────────────────────────┐
                                            │  🔗 Link works only ONCE     │
                                            │  ⏰ Expires in 24 hours       │
                                            │  📊 Tracked in database       │
                                            └──────────────────────────────┘
```

## 🔗 One-Time Invite Links

Each confirmed payment generates a unique invite link:
- **member_limit=1** - Only 1 person can use it
- **expire_date** - Link expires after 24 hours
- **Tracked** - All links stored in database
- **No sharing** - Link becomes invalid after use

## 🤖 Bot Commands

| Command | Description | Access |
|---------|-------------|--------|
| `/start` | Start bot, show payment options | Everyone |
| `/help` | Show help information | Everyone |
| `/confirm <id>` | Manually confirm payment | Admin only |
| `/stats` | View payment & invite statistics | Admin only |

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src --cov-report=term-missing
```

## 📁 Project Structure

```
telegram-paywall-bot/
├── main.py                     # Entry point
├── src/
│   ├── bot/
│   │   ├── app.py              # Bot application setup
│   │   ├── texts.py            # Message templates
│   │   ├── keyboards.py        # Inline keyboards
│   │   └── handlers/
│   │       ├── commands.py     # /start, /help, /confirm, /stats
│   │       ├── callbacks.py    # Button handlers
│   │       └── messages.py     # Text message handler
│   ├── core/
│   │   ├── config.py           # Configuration settings
│   │   └── database.py         # PostgreSQL operations
│   └── services/
│       ├── payment.py          # Payment logic (DB/JSON)
│       ├── invite.py           # Invite link management
│       └── crypto/
│           ├── checker.py      # Main crypto checker
│           ├── tron.py         # TRON (TRC20) verification
│           ├── ethereum.py     # ETH/ERC20 verification
│           └── bitcoin.py      # BTC verification
├── tests/
│   ├── test_payment.py         # Payment tests
│   ├── test_config.py          # Config tests
│   ├── test_crypto.py          # Crypto checker tests
│   └── test_bot.py             # Bot tests
├── requirements.txt            # Dependencies
├── Procfile                    # Heroku worker
├── runtime.txt                 # Python 3.11.7
└── README.md                   # Documentation
```

## 🗄️ Database Schema

```sql
-- Payments table
CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    payment_id VARCHAR(12) UNIQUE NOT NULL,
    user_id BIGINT NOT NULL,
    username VARCHAR(255),
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW(),
    confirmed_at TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE
);

-- One-time invite links
CREATE TABLE invite_links (
    id SERIAL PRIMARY KEY,
    payment_id VARCHAR(12) REFERENCES payments(payment_id),
    user_id BIGINT NOT NULL,
    invite_link TEXT NOT NULL,
    is_used BOOLEAN DEFAULT FALSE,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    used_at TIMESTAMP
);
```

## ⚠️ Error Handling

- **Network error** → User sees "Contact Admin" button
- **Transaction not found** → User can retry or contact admin
- **Invite creation failed** → Admin notified automatically
- **All errors logged** → Check with `heroku logs`

## 🔒 Security

- ✅ One-time invite links (can't be shared)
- ✅ Links expire after 24 hours
- ✅ All data in PostgreSQL (persistent)
- ✅ Admin-only commands
- ✅ Sensitive data in environment variables

## 📄 License

MIT License - free to use and modify.

---

<p align="center">
  <b>Built with ❤️ for Telegram communities</b>
</p>
