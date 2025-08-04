# Tap2Tip

🚀 **P2P Tipping System for Creators on the Hathor Blockchain**

A Telegram Mini App enabling one-tap tipping for creators with batched on-chain settlements, leaderboards, and NFT badge rewards.

[![CI/CD](https://github.com/sambitsargam/Tap2Tip/actions/workflows/ci.yml/badge.svg)](https://github.com/sambitsargam/Tap2Tip/actions/workflows/ci.yml)
[![Coverage](https://codecov.io/gh/sambitsargam/Tap2Tip/branch/main/graph/badge.svg)](https://codecov.io/gh/sambitsargam/Tap2Tip)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🌟 Features

- **🔥 One-Tap Tipping**: Send HTR tips to creators instantly via Telegram
- **⚡ Batched Processing**: Efficient on-chain settlements every minute
- **🏆 Leaderboards**: Track top creators and supporters
- **🎖️ NFT Badges**: Earn exclusive badges for being a top supporter
- **💰 Queue System**: Tips are queued instantly and processed in batches
- **🔒 Secure**: Built on Hathor blockchain with robust security

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- PostgreSQL database
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- Hathor wallet with testnet/mainnet HTR

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/sambitsargam/Tap2Tip.git
   cd Tap2Tip
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Initialize database**
   ```bash
   alembic upgrade head
   ```

6. **Run the application**
   ```bash
   python -m src.main
   ```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the project root with the following variables:

```env
# Telegram Bot Configuration
TELEGRAM_TOKEN=your_telegram_bot_token_here

# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/tap2tip

# Hathor Network Configuration
HATHOR_NETWORK=testnet  # or mainnet
HATHOR_WIF=your_wallet_private_key_here
HATHOR_NODE_URL=https://node1.testnet.hathor.network/v1a/

# Application Configuration
BATCH_INTERVAL_SECONDS=60
LEADERBOARD_CACHE_TTL=30
MIN_TIP_AMOUNT=1
MAX_TIP_AMOUNT=1000

# Optional: NFT Badge Configuration
ENABLE_NFT_BADGES=false
BADGE_CONTRACT_ADDRESS=

# Development Configuration
DEBUG=false
LOG_LEVEL=INFO
```

### Database Setup

1. **Install PostgreSQL** and create a database:
   ```sql
   CREATE DATABASE tap2tip;
   CREATE USER tap2tip_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE tap2tip TO tap2tip_user;
   ```

2. **Run migrations**:
   ```bash
   alembic upgrade head
   ```

## 🤖 Bot Commands

### For Users (Supporters)

- `/start` - Welcome message and help
- `/tip @username <amount>` - Send a tip to a creator
- `/mytips` - View your tipping history
- `/leaderboard` - View top creators and supporters
- `/balance` - Check tip balance information
- `/help` - Show help message

### For Creators

- `/register <hathor_address>` - Register as a creator with your Hathor address

### Examples

```
/tip @creator123 10
/register HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp
/leaderboard
```

## 🏗️ Architecture

### System Components

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  Telegram Bot   │◄──►│   Application    │◄──►│ Hathor Client   │
│                 │    │                  │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                        │                       │
         ▼                        ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   PostgreSQL    │    │ Batch Processor  │    │ Hathor Network  │
│   Database      │    │  (APScheduler)   │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### Data Flow

1. **Tip Creation**: User sends `/tip @creator 10` command
2. **Validation**: Bot validates creator existence and tip amount
3. **Queue**: Tip is added to `tip_queue` table with `pending` status
4. **Batch Processing**: APScheduler runs every 60 seconds
5. **Grouping**: Tips are grouped by creator for efficient batching
6. **Transaction**: Batched HTR transaction is created and signed
7. **Submission**: Transaction is submitted to Hathor network
8. **Recording**: Successful tips are moved to `tip_records` table
9. **Updates**: User totals and leaderboards are updated

## 🗄️ Database Schema

### Tables

- **`creators`**: Registered creators with Hathor addresses
- **`supporters`**: Users who send tips
- **`tip_queue`**: Pending tips waiting for batch processing
- **`tip_records`**: Completed tip transactions
- **`alembic_version`**: Database migration version

### Relationships

```sql
creators (1) ──── (N) tip_records (N) ──── (1) supporters
    │                                            │
    └──── (N) tip_queue (N) ─────────────────────┘
```

## 🧪 Testing

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_bot.py

# Run specific test
pytest tests/test_bot.py::TestTelegramBot::test_tip_command_success
```

### Test Coverage

The project maintains 100% test coverage across:

- **Bot Commands**: All Telegram bot handlers
- **Hathor Client**: Blockchain interaction methods
- **Batch Processor**: Tip processing logic
- **Database Models**: SQLAlchemy models and relationships
- **Leaderboard**: Ranking and caching logic

## 🚀 Deployment

### Using Docker

```bash
# Build image
docker build -t tap2tip .

# Run container
docker run -d --name tap2tip --env-file .env tap2tip
```

### Using Docker Compose

```bash
# Start services (app + PostgreSQL)
docker-compose up -d

# View logs
docker-compose logs -f tap2tip
```

### Production Checklist

- [ ] Set `HATHOR_NETWORK=mainnet` for production
- [ ] Use strong PostgreSQL credentials
- [ ] Enable SSL for database connections
- [ ] Set appropriate `MIN_TIP_AMOUNT` and `MAX_TIP_AMOUNT`
- [ ] Configure log rotation
- [ ] Set up monitoring and alerts
- [ ] Enable NFT badges if desired

## 🔧 Development

### Project Structure

```
Tap2Tip/
├── src/
│   ├── __init__.py
│   ├── main.py              # Application entry point
│   ├── bot.py               # Telegram bot implementation
│   ├── hathor_client.py     # Hathor blockchain client
│   ├── models.py            # Database models
│   ├── tasks.py             # Batch processing tasks
│   ├── leaderboard.py       # Leaderboard management
│   └── nano_contracts/
│       ├── __init__.py
│       └── badge.py         # NFT badge contracts
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Test configuration
│   ├── test_bot.py          # Bot tests
│   └── test_hathor_client.py # Hathor client tests
├── alembic/
│   ├── versions/
│   │   └── 001_initial_schema.py
│   ├── env.py
│   └── script.py.mako
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI/CD
├── requirements.txt
├── alembic.ini
├── .env.example
├── README.md
├── CONTRIBUTING.md
└── LICENSE
```

### Code Style

The project uses:

- **Black** for code formatting
- **Flake8** for linting
- **MyPy** for type checking
- **pytest** for testing

Run code quality checks:

```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Type check
mypy src/

# Run all checks
make lint  # if Makefile is available
```

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### Quick Contribution Guide

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes and add tests
4. Ensure all tests pass: `pytest`
5. Commit your changes: `git commit -am 'Add amazing feature'`
6. Push to your branch: `git push origin feature/amazing-feature`
7. Create a Pull Request

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Hathor Network](https://hathor.network/) for the blockchain infrastructure
- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) for the Telegram bot framework
- [SQLAlchemy](https://www.sqlalchemy.org/) for the database ORM
- [APScheduler](https://apscheduler.readthedocs.io/) for task scheduling

## 📞 Support

- **Documentation**: Check this README and inline code comments
- **Issues**: [GitHub Issues](https://github.com/sambitsargam/Tap2Tip/issues)
- **Discussions**: [GitHub Discussions](https://github.com/sambitsargam/Tap2Tip/discussions)
- **Telegram**: [@Tap2TipSupport](https://t.me/Tap2TipSupport)

## 🗺️ Roadmap

- [ ] **Web Dashboard**: Creator analytics and tip management
- [ ] **Mobile App**: Native iOS/Android applications
- [ ] **Multi-Token Support**: Support for HTR tokens and custom tokens
- [ ] **Subscription Tipping**: Recurring tip subscriptions
- [ ] **Creator Tools**: Advanced creator management features
- [ ] **Analytics**: Advanced tipping analytics and insights

---

Built with ❤️ by [@sambitsargam](https://github.com/sambitsargam) for the Hathor community.
