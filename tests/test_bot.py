"""
Tests for bot commands and functionality.
"""

import pytest
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from src.bot import TelegramBot
from src.models import Creator, Supporter, TipQueue


class TestTelegramBot:
    """Test cases for Telegram bot functionality."""
    
    @pytest.fixture
    def telegram_bot(self, test_database, mock_hathor_client, mock_leaderboard_manager):
        """Create a TelegramBot instance for testing."""
        return TelegramBot(
            token="test_token",
            session_factory=test_database,
            hathor_client=mock_hathor_client,
            leaderboard_manager=mock_leaderboard_manager,
            min_tip_amount=Decimal("1"),
            max_tip_amount=Decimal("1000")
        )
    
    @pytest.mark.asyncio
    async def test_start_command(self, telegram_bot, mock_telegram_update, mock_telegram_context):
        """Test /start command."""
        await telegram_bot.start_command(mock_telegram_update, mock_telegram_context)
        
        # Verify reply was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        
        # Check that welcome message contains key information
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        
        assert "Welcome to Tap2Tip" in message_text
        assert "/tip" in message_text
        assert "/register" in message_text
        assert "/leaderboard" in message_text
    
    @pytest.mark.asyncio
    async def test_register_command_success(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context,
        test_database
    ):
        """Test successful creator registration."""
        # Setup context with valid address
        mock_telegram_context.args = ["HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp"]
        
        await telegram_bot.register_command(mock_telegram_update, mock_telegram_context)
        
        # Verify creator was created in database
        session = test_database()
        creator = session.query(Creator).filter_by(
            telegram_id=987654321
        ).first()
        
        assert creator is not None
        assert creator.username == "testsupporter"
        assert creator.hathor_address == "HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp"
        
        session.close()
        
        # Verify success message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        assert "Registration Successful" in message_text
    
    @pytest.mark.asyncio
    async def test_register_command_invalid_args(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context
    ):
        """Test registration with invalid arguments."""
        # No arguments provided
        mock_telegram_context.args = []
        
        await telegram_bot.register_command(mock_telegram_update, mock_telegram_context)
        
        # Verify error message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        assert "Usage:" in message_text
    
    @pytest.mark.asyncio
    async def test_tip_command_success(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context,
        sample_creator,
        test_database
    ):
        """Test successful tip command."""
        # Setup context
        mock_telegram_context.args = ["@testcreator", "10"]
        
        await telegram_bot.tip_command(mock_telegram_update, mock_telegram_context)
        
        # Verify tip was queued
        session = test_database()
        tip = session.query(TipQueue).first()
        
        assert tip is not None
        assert tip.amount == Decimal("10")
        assert tip.status == "pending"
        assert tip.creator_id == sample_creator.id
        
        session.close()
        
        # Verify success message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        assert "Tip Queued" in message_text
    
    @pytest.mark.asyncio
    async def test_tip_command_invalid_amount(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context,
        sample_creator
    ):
        """Test tip command with invalid amount."""
        # Setup context with invalid amount
        mock_telegram_context.args = ["@testcreator", "invalid"]
        
        await telegram_bot.tip_command(mock_telegram_update, mock_telegram_context)
        
        # Verify error message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        assert "Invalid amount" in message_text
    
    @pytest.mark.asyncio
    async def test_tip_command_amount_too_low(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context,
        sample_creator
    ):
        """Test tip command with amount below minimum."""
        # Setup context with low amount
        mock_telegram_context.args = ["@testcreator", "0.5"]
        
        await telegram_bot.tip_command(mock_telegram_update, mock_telegram_context)
        
        # Verify error message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        assert "Minimum tip amount" in message_text
    
    @pytest.mark.asyncio
    async def test_tip_command_creator_not_found(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context
    ):
        """Test tip command for non-existent creator."""
        # Setup context with non-existent creator
        mock_telegram_context.args = ["@nonexistent", "10"]
        
        await telegram_bot.tip_command(mock_telegram_update, mock_telegram_context)
        
        # Verify error message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        assert "not found" in message_text
    
    @pytest.mark.asyncio
    async def test_my_tips_command(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context,
        sample_supporter,
        sample_creator
    ):
        """Test /mytips command."""
        # Set user as both supporter and creator
        mock_telegram_update.effective_user.id = sample_supporter.telegram_id
        
        await telegram_bot.my_tips_command(mock_telegram_update, mock_telegram_context)
        
        # Verify response was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        
        assert "Tip Summary" in message_text
        assert "Tips Sent" in message_text
    
    @pytest.mark.asyncio
    async def test_leaderboard_command(
        self, 
        telegram_bot, 
        mock_telegram_update, 
        mock_telegram_context,
        mock_leaderboard_manager
    ):
        """Test /leaderboard command."""
        # Mock leaderboard data
        mock_leaderboard_manager.get_top_creators.return_value = [
            {"username": "creator1", "total_received": 100.0},
            {"username": "creator2", "total_received": 50.0}
        ]
        mock_leaderboard_manager.get_top_supporters.return_value = [
            {"username": "supporter1", "total_tipped": 75.0},
            {"username": "supporter2", "total_tipped": 25.0}
        ]
        
        await telegram_bot.leaderboard_command(mock_telegram_update, mock_telegram_context)
        
        # Verify response was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        message_text = call_args[0][0]
        
        assert "Top Creators" in message_text
        assert "Top Supporters" in message_text
        assert "creator1" in message_text
        assert "supporter1" in message_text
