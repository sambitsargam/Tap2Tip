"""
Tests for the main application module.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from decimal import Decimal

from src.main import TapToTipApplication, main


class TestTapToTipApplication:
    """Test cases for TapToTipApplication."""
    
    @pytest.fixture
    def mock_env_vars(self):
        """Mock environment variables."""
        return {
            'TELEGRAM_TOKEN': 'test_token',
            'DATABASE_URL': 'sqlite:///:memory:',
            'HATHOR_NETWORK': 'testnet',
            'HATHOR_WIF': 'test_wif',
            'HATHOR_NODE_URL': 'https://test.node.com',
            'BATCH_INTERVAL_SECONDS': '30',
            'LEADERBOARD_CACHE_TTL': '60',
            'MIN_TIP_AMOUNT': '1',
            'MAX_TIP_AMOUNT': '1000',
            'DEBUG': 'true'
        }
    
    @pytest.fixture
    def app_instance(self):
        """Create TapToTipApplication instance."""
        return TapToTipApplication()
    
    def test_load_config_success(self, app_instance, mock_env_vars):
        """Test successful configuration loading."""
        with patch.dict('os.environ', mock_env_vars):
            config = app_instance._load_config()
            
            assert config['TELEGRAM_TOKEN'] == 'test_token'
            assert config['DATABASE_URL'] == 'sqlite:///:memory:'
            assert config['HATHOR_NETWORK'] == 'testnet'
            assert config['BATCH_INTERVAL_SECONDS'] == 30
            assert config['MIN_TIP_AMOUNT'] == Decimal('1')
            assert config['DEBUG'] is True
    
    def test_load_config_missing_required(self, app_instance):
        """Test configuration loading with missing required variables."""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="Missing required environment variables"):
                app_instance._load_config()
    
    def test_load_config_defaults(self, app_instance):
        """Test configuration loading with default values."""
        minimal_env = {
            'TELEGRAM_TOKEN': 'test_token',
            'DATABASE_URL': 'sqlite:///:memory:'
        }
        
        with patch.dict('os.environ', minimal_env, clear=True):
            config = app_instance._load_config()
            
            assert config['HATHOR_NETWORK'] == 'testnet'
            assert config['BATCH_INTERVAL_SECONDS'] == 60
            assert config['LEADERBOARD_CACHE_TTL'] == 30
            assert config['MIN_TIP_AMOUNT'] == Decimal('1')
            assert config['MAX_TIP_AMOUNT'] == Decimal('1000')
            assert config['DEBUG'] is False
    
    @pytest.mark.asyncio
    async def test_initialize_success(self, app_instance, mock_env_vars):
        """Test successful application initialization."""
        with patch.dict('os.environ', mock_env_vars):
            with patch('src.main.create_database_engine') as mock_engine:
                with patch('src.main.init_database') as mock_init_db:
                    with patch('src.main.create_session_factory') as mock_session:
                        with patch('src.main.create_hathor_client') as mock_hathor:
                            with patch('src.main.create_leaderboard_manager') as mock_leaderboard:
                                with patch('src.main.create_batch_processor') as mock_batch:
                                    with patch('src.main.create_telegram_bot') as mock_bot:
                                        
                                        # Setup mocks
                                        mock_session.return_value = MagicMock()
                                        mock_hathor.return_value = MagicMock()
                                        mock_leaderboard.return_value = MagicMock()
                                        mock_batch.return_value = MagicMock()
                                        
                                        mock_telegram_bot = MagicMock()
                                        mock_telegram_bot.setup_application.return_value = MagicMock()
                                        mock_bot.return_value = mock_telegram_bot
                                        
                                        await app_instance.initialize()
                                        
                                        # Verify all components were initialized
                                        mock_engine.assert_called_once()
                                        mock_init_db.assert_called_once()
                                        mock_session.assert_called_once()
                                        mock_hathor.assert_called_once()
                                        mock_leaderboard.assert_called_once()
                                        mock_batch.assert_called_once()
                                        mock_bot.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_application(self, app_instance):
        """Test starting the application."""
        # Mock all dependencies
        app_instance.batch_processor = MagicMock()
        app_instance.telegram_app = AsyncMock()
        app_instance.running = False
        
        async def mock_start():
            app_instance.running = True
            await asyncio.sleep(0.1)  # Simulate short run
            app_instance.running = False
        
        with patch.object(app_instance, 'start', side_effect=mock_start):
            await app_instance.start()
        
        # Verify start was called
        app_instance.batch_processor.start_scheduler.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_stop_application(self, app_instance):
        """Test stopping the application."""
        # Mock dependencies
        app_instance.batch_processor = MagicMock()
        app_instance.telegram_app = AsyncMock()
        app_instance.running = True
        
        await app_instance.stop()
        
        assert app_instance.running is False
        app_instance.batch_processor.stop_scheduler.assert_called_once()
        app_instance.telegram_app.stop.assert_called_once()


@pytest.mark.asyncio
async def test_main_function():
    """Test the main function."""
    with patch('src.main.TapToTipApplication') as mock_app_class:
        mock_app = AsyncMock()
        mock_app_class.return_value = mock_app
        
        # Mock signal handling
        with patch('signal.signal') as mock_signal:
            # Run main function briefly
            main_task = asyncio.create_task(main())
            await asyncio.sleep(0.1)  # Let it start
            main_task.cancel()
            
            try:
                await main_task
            except asyncio.CancelledError:
                pass
            
            # Verify app was created and initialized
            mock_app_class.assert_called_once()
            mock_app.initialize.assert_called_once()


@pytest.mark.asyncio
async def test_signal_handling():
    """Test signal handling for graceful shutdown."""
    app = TapToTipApplication()
    app.running = True
    app.batch_processor = MagicMock()
    app.telegram_app = AsyncMock()
    
    # Test signal handler
    await app.stop()
    
    assert app.running is False
