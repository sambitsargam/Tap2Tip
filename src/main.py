"""
Main application entry point for Tap2Tip.

This module initializes and runs the Telegram bot with all components
including database, Hathor client, batch processor, and leaderboard manager.
"""

import asyncio
import logging
import os
import signal
import sys
from decimal import Decimal

from dotenv import load_dotenv

from .models import create_database_engine, create_session_factory, init_database
from .hathor_client import create_hathor_client
from .leaderboard import create_leaderboard_manager
from .tasks import create_batch_processor
from .bot import create_telegram_bot

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('tap2tip.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


class TapToTipApplication:
    """
    Main application class that orchestrates all components.
    """
    
    def __init__(self):
        """Initialize the application with all components."""
        self.telegram_bot = None
        self.batch_processor = None
        self.session_factory = None
        self.running = False
    
    async def initialize(self):
        """
        Initialize all application components.
        """
        try:
            logger.info("Initializing Tap2Tip application...")
            
            # Get configuration from environment
            config = self._load_config()
            
            # Initialize database
            logger.info("Initializing database...")
            engine = create_database_engine(config['DATABASE_URL'])
            init_database(engine)
            self.session_factory = create_session_factory(engine)
            
            # Initialize Hathor client
            logger.info("Initializing Hathor client...")
            hathor_client = create_hathor_client(
                node_url=config['HATHOR_NODE_URL'],
                network=config['HATHOR_NETWORK']
            )
            
            # Initialize leaderboard manager
            logger.info("Initializing leaderboard manager...")
            leaderboard_manager = create_leaderboard_manager(
                session_factory=self.session_factory,
                cache_ttl=config['LEADERBOARD_CACHE_TTL']
            )
            
            # Initialize batch processor
            logger.info("Initializing batch processor...")
            self.batch_processor = create_batch_processor(
                session_factory=self.session_factory,
                hathor_client=hathor_client,
                leaderboard_manager=leaderboard_manager,
                batch_interval_seconds=config['BATCH_INTERVAL_SECONDS']
            )
            
            # Initialize Telegram bot
            logger.info("Initializing Telegram bot...")
            self.telegram_bot = create_telegram_bot(
                token=config['TELEGRAM_TOKEN'],
                session_factory=self.session_factory,
                hathor_client=hathor_client,
                leaderboard_manager=leaderboard_manager,
                min_tip_amount=config['MIN_TIP_AMOUNT'],
                max_tip_amount=config['MAX_TIP_AMOUNT']
            )
            
            # Setup Telegram application
            self.telegram_app = self.telegram_bot.setup_application()
            
            logger.info("Application initialized successfully!")
            
        except Exception as e:
            logger.error(f"Failed to initialize application: {e}")
            raise
    
    def _load_config(self) -> dict:
        """
        Load configuration from environment variables.
        
        Returns:
            Configuration dictionary
        """
        config = {
            'TELEGRAM_TOKEN': os.getenv('TELEGRAM_TOKEN'),
            'DATABASE_URL': os.getenv('DATABASE_URL'),
            'HATHOR_NETWORK': os.getenv('HATHOR_NETWORK', 'testnet'),
            'HATHOR_NODE_URL': os.getenv('HATHOR_NODE_URL', 'https://node1.testnet.hathor.network/v1a/'),
            'BATCH_INTERVAL_SECONDS': int(os.getenv('BATCH_INTERVAL_SECONDS', '60')),
            'LEADERBOARD_CACHE_TTL': int(os.getenv('LEADERBOARD_CACHE_TTL', '30')),
            'MIN_TIP_AMOUNT': Decimal(os.getenv('MIN_TIP_AMOUNT', '1')),
            'MAX_TIP_AMOUNT': Decimal(os.getenv('MAX_TIP_AMOUNT', '1000')),
            'DEBUG': os.getenv('DEBUG', 'false').lower() == 'true'
        }
        
        # Validate required config
        required_vars = ['TELEGRAM_TOKEN', 'DATABASE_URL']
        missing_vars = [var for var in required_vars if not config[var]]
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {missing_vars}")
        
        # Set log level based on debug flag
        if config['DEBUG']:
            logging.getLogger().setLevel(logging.DEBUG)
        
        return config
    
    async def start(self):
        """
        Start the application.
        """
        try:
            logger.info("Starting Tap2Tip application...")
            
            # Start batch processor
            logger.info("Starting batch processor...")
            self.batch_processor.start_scheduler()
            
            # Start Telegram bot
            logger.info("Starting Telegram bot...")
            await self.telegram_app.initialize()
            await self.telegram_app.start()
            
            self.running = True
            logger.info("Application started successfully! Bot is now running...")
            
            # Keep the application running
            while self.running:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Error starting application: {e}")
            await self.stop()
            raise
    
    async def stop(self):
        """
        Stop the application gracefully.
        """
        logger.info("Stopping Tap2Tip application...")
        
        self.running = False
        
        # Stop batch processor
        if self.batch_processor:
            logger.info("Stopping batch processor...")
            self.batch_processor.stop_scheduler()
        
        # Stop Telegram bot
        if self.telegram_app:
            logger.info("Stopping Telegram bot...")
            await self.telegram_app.stop()
        
        logger.info("Application stopped successfully!")
    
    def setup_signal_handlers(self):
        """
        Setup signal handlers for graceful shutdown.
        """
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down...")
            self.running = False
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """
    Main entry point for the application.
    """
    app = TapToTipApplication()
    
    try:
        # Setup signal handlers
        app.setup_signal_handlers()
        
        # Initialize and start application
        await app.initialize()
        await app.start()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)
    finally:
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
