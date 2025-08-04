"""
Test configuration and fixtures for Tap2Tip tests.
"""

import pytest
import pytest_asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import AsyncMock, MagicMock
from decimal import Decimal

from src.models import Base, Creator, Supporter
from src.hathor_client import HathorClient
from src.leaderboard import LeaderboardManager
from src.bot import TelegramBot


@pytest.fixture
def test_database():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine('sqlite:///:memory:', echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session


@pytest.fixture
def mock_hathor_client():
    """Create a mock Hathor client for testing."""
    client = AsyncMock(spec=HathorClient)
    client.validate_address.return_value = True
    client.build_and_sign_transfer.return_value = b"mock_tx_bytes"
    client.submit_transaction.return_value = "mock_tx_hash"
    client.fetch_transaction_status.return_value = {
        "confirmed": True,
        "block_height": 12345
    }
    client.get_address_balance.return_value = Decimal("100.0")
    return client


@pytest.fixture
def mock_leaderboard_manager(test_database):
    """Create a leaderboard manager with test database."""
    return LeaderboardManager(test_database, cache_ttl=1)


@pytest.fixture
def sample_creator(test_database):
    """Create a sample creator for testing."""
    session = test_database()
    creator = Creator(
        telegram_id=123456789,
        username="testcreator",
        hathor_address="HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp",
        total_received=Decimal("50.0")
    )
    session.add(creator)
    session.commit()
    session.close()
    return creator


@pytest.fixture
def sample_supporter(test_database):
    """Create a sample supporter for testing."""
    session = test_database()
    supporter = Supporter(
        telegram_id=987654321,
        username="testsupporter",
        total_tipped=Decimal("25.0")
    )
    session.add(supporter)
    session.commit()
    session.close()
    return supporter


@pytest.fixture
def mock_telegram_update():
    """Create a mock Telegram update object."""
    update = MagicMock()
    update.effective_user.id = 987654321
    update.effective_user.username = "testsupporter"
    update.message.reply_text = AsyncMock()
    return update


@pytest.fixture
def mock_telegram_context():
    """Create a mock Telegram context object."""
    context = MagicMock()
    context.args = []
    return context
