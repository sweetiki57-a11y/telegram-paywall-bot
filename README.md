# 🔐 Telegram Paywall Bot

Telegram-бот для продажи доступа к приватной группе с оплатой криптовалютой.

## ✨ Возможности

- 💳 **Оплата криптой**: BTC, ETH, USDT (TRC20/ERC20)
- 📅 **Система подписок**: 1 месяц ($10) и 3 месяца ($25)
- 🔗 **Одноразовые ссылки**: автогенерация с ограниченным сроком
- 🔍 **Автопроверка**: проверка блокчейна каждые 2 минуты
- 👢 **Автокик**: удаление пользователей с истёкшей подпиской
- ⏰ **Уведомления**: напоминания об истечении подписки
- 📊 **Статистика**: команда /stats для админа

## 🏗 Структура проекта

```
telegram-paywall-bot/
├── main.py                     # Entry point
├── src/
│   ├── core/
│   │   ├── config.py          # Конфигурация и настройки
│   │   └── database.py        # PostgreSQL операции
│   ├── services/
│   │   ├── payment.py         # Логика платежей
│   │   ├── subscription.py    # Логика подписок
│   │   ├── invite.py          # Управление инвайтами
│   │   └── crypto/
│   │       ├── checker.py     # Проверка платежей
│   │       ├── tron.py        # USDT TRC20
│   │       ├── ethereum.py    # ETH/ERC20
│   │       └── bitcoin.py     # BTC
│   └── bot/
│       ├── app.py             # Инициализация бота
│       ├── texts.py           # Шаблоны сообщений
│       ├── keyboards.py       # Клавиатуры
│       └── handlers/
│           ├── commands.py    # /start, /help, /confirm, /stats
│           ├── callbacks.py   # Обработка кнопок
│           └── messages.py    # Текстовые сообщения
└── tests/                     # Unit тесты
```

## 🚀 Деплой на Heroku

### 1. Создание приложения

```bash
# Установка Heroku CLI
brew install heroku/brew/heroku

# Логин
heroku login

# Создание приложения
heroku create your-paywall-bot
```

### 2. Подключение PostgreSQL

```bash
# Добавление базы данных (бесплатный план)
heroku addons:create heroku-postgresql:mini

# Проверка
heroku config:get DATABASE_URL
```

### 3. Настройка переменных окружения

```bash
# Токен бота
heroku config:set TELEGRAM_BOT_TOKEN=your_bot_token

# ID приватной группы (получить через @userinfobot)
heroku config:set PRIVATE_GROUP_ID=-1001234567890

# Админ
heroku config:set ADMIN_ID=998336047
heroku config:set ADMIN_USERNAME=your_admin_username

# Крипто-кошельки
heroku config:set USDT_TRC20_WALLET=TYour_TRC20_Address
heroku config:set ETH_WALLET=0xYour_ETH_Address
heroku config:set BTC_WALLET=your_BTC_Address

# Опционально
heroku config:set INVITE_LINK_HOURS=24
```

### 4. Деплой

```bash
git push heroku main
```

### 5. Запуск воркера

```bash
# Важно! Для ботов нужен worker, не web
heroku ps:scale web=0 worker=1

# Проверка логов
heroku logs --tail
```

## 🔧 Локальный запуск

### 1. Установка зависимостей

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Создание .env файла

```env
TELEGRAM_BOT_TOKEN=your_bot_token
PRIVATE_GROUP_ID=-1001234567890
ADMIN_ID=998336047
ADMIN_USERNAME=admin

# Крипто-кошельки
USDT_TRC20_WALLET=TYour_TRC20_Address
ETH_WALLET=0xYour_ETH_Address
BTC_WALLET=your_BTC_Address

# Для локального тестирования без БД (опционально)
# DATABASE_URL=postgresql://user:pass@localhost/dbname
```

### 3. Запуск

```bash
python main.py
```

## 📊 Команды бота

### Для пользователей:
- `/start` — главное меню
- `/help` — помощь

### Для админа:
- `/confirm <payment_id>` — подтвердить платёж вручную
- `/stats` — статистика платежей и подписок

## 💰 Система подписок

| План | Длительность | Цена |
|------|--------------|------|
| 1 месяц | 30 дней | $10 |
| 3 месяца | 90 дней | $25 |

### Автоматические задачи:
- **Каждые 2 минуты**: проверка платежей в блокчейне
- **Каждый час**: проверка истёкших подписок + автокик
- **Каждые 12 часов**: уведомления об истекающих подписках

## 🛡 Безопасность

- ✅ Токены в переменных окружения
- ✅ Одноразовые инвайт-ссылки
- ✅ Проверка прав админа
- ✅ Автоудаление из группы при истечении

## 🧪 Тестирование

```bash
# Все тесты
pytest tests/ -v

# С покрытием
pytest tests/ -v --cov=src --cov-report=html
```

## 📝 Переменные окружения

| Переменная | Обязательно | Описание |
|------------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | ✅ | Токен бота от @BotFather |
| `PRIVATE_GROUP_ID` | ✅ | ID приватной группы |
| `DATABASE_URL` | ✅ (prod) | PostgreSQL URL |
| `ADMIN_ID` | ❌ | Telegram ID админа |
| `ADMIN_USERNAME` | ❌ | Username админа |
| `USDT_TRC20_WALLET` | ❌ | Адрес USDT TRC20 |
| `ETH_WALLET` | ❌ | Адрес ETH |
| `BTC_WALLET` | ❌ | Адрес BTC |
| `INVITE_LINK_HOURS` | ❌ | Время жизни ссылки (по умолчанию 24ч) |

## 🔄 Миграция базы данных

База автоматически создаётся при первом запуске. Таблицы:

- `payments` — платежи
- `subscriptions` — подписки пользователей
- `invite_links` — инвайт-ссылки

## ⚠️ Важно

1. Бот должен быть **админом** в приватной группе для создания инвайтов
2. На Heroku нужен **worker dyno**, не web
3. В бесплатном плане Heroku dyno засыпает — нужен платный план для 24/7

## 📄 Лицензия

MIT
