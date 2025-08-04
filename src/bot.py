"""
Telegram bot implementation for Tap2Tip application.

This module implements the Telegram bot handlers for the P2P tipping system,
including commands for tipping, leaderboards, and user management.
"""

import logging
import os
import re
from decimal import Decimal
from typing import Optional

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, ContextTypes, MessageHandler,
    filters, CallbackContext
)
from sqlalchemy.orm import Session

from .models import Creator, Supporter, TipQueue, create_session_factory
from .leaderboard import LeaderboardManager
from .hathor_client import HathorClient

logger = logging.getLogger(__name__)


class TelegramBot:
    """
    Telegram bot for handling tipping commands and interactions.
    """
    
    def __init__(
        self, 
        token: str, 
        session_factory, 
        hathor_client: HathorClient,
        leaderboard_manager: LeaderboardManager,
        min_tip_amount: Decimal = Decimal("1"),
        max_tip_amount: Decimal = Decimal("1000")
    ):
        """
        Initialize Telegram bot.
        
        Args:
            token: Telegram bot token
            session_factory: SQLAlchemy session factory
            hathor_client: Hathor blockchain client
            leaderboard_manager: Leaderboard management instance
            min_tip_amount: Minimum allowed tip amount
            max_tip_amount: Maximum allowed tip amount
        """
        self.token = token
        self.session_factory = session_factory
        self.hathor_client = hathor_client
        self.leaderboard_manager = leaderboard_manager
        self.min_tip_amount = min_tip_amount
        self.max_tip_amount = max_tip_amount
        self.application = None
    
    def setup_application(self) -> Application:
        """
        Set up the Telegram application with handlers.
        
        Returns:
            Configured Application instance
        """
        self.application = Application.builder().token(self.token).build()
        
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("tip", self.tip_command))
        self.application.add_handler(CommandHandler("leaderboard", self.leaderboard_command))
        self.application.add_handler(CommandHandler("mytips", self.my_tips_command))
        self.application.add_handler(CommandHandler("register", self.register_command))
        self.application.add_handler(CommandHandler("balance", self.balance_command))
        
        # Error handler
        self.application.add_error_handler(self.error_handler)
        
        return self.application
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /start command.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        welcome_text = """
🚀 *Welcome to Tap2Tip!* 

Tap2Tip is a peer-to-peer tipping system for creators on the Hathor blockchain.

*Available Commands:*
• `/tip @username <amount>` - Send a tip to a creator
• `/register <hathor_address>` - Register as a creator
• `/leaderboard` - View top creators and supporters
• `/mytips` - View your tipping history
• `/balance` - Check your tip balance
• `/help` - Show this help message

*How it works:*
1. Creators register with their Hathor address
2. Supporters can tip creators instantly
3. Tips are batched and settled on-chain every minute
4. Earn badges for being a top supporter! 🏆

Get started by registering as a creator or sending your first tip!
        """
        
        await update.message.reply_text(
            welcome_text, 
            parse_mode='Markdown',
            disable_web_page_preview=True
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /help command.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        await self.start_command(update, context)
    
    async def tip_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /tip command.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        try:
            # Parse command arguments
            if not context.args or len(context.args) < 2:
                await update.message.reply_text(
                    "❌ Usage: `/tip @username <amount>`\n"
                    "Example: `/tip @creator123 10`",
                    parse_mode='Markdown'
                )
                return
            
            # Extract username and amount
            username_arg = context.args[0]
            amount_arg = context.args[1]
            
            # Validate username format
            if not username_arg.startswith('@'):
                await update.message.reply_text(
                    "❌ Username must start with @\n"
                    "Example: `/tip @creator123 10`",
                    parse_mode='Markdown'
                )
                return
            
            username = username_arg[1:]  # Remove @ symbol
            
            # Validate amount
            try:
                amount = Decimal(amount_arg)
            except:
                await update.message.reply_text(
                    "❌ Invalid amount. Please enter a valid number.\n"
                    "Example: `/tip @creator123 10`",
                    parse_mode='Markdown'
                )
                return
            
            # Check amount limits
            if amount < self.min_tip_amount:
                await update.message.reply_text(
                    f"❌ Minimum tip amount is {self.min_tip_amount} HTR",
                    parse_mode='Markdown'
                )
                return
            
            if amount > self.max_tip_amount:
                await update.message.reply_text(
                    f"❌ Maximum tip amount is {self.max_tip_amount} HTR",
                    parse_mode='Markdown'
                )
                return
            
            # Process tip
            await self._process_tip(update, username, amount)
            
        except Exception as e:
            logger.error(f"Error in tip command: {e}")
            await update.message.reply_text(
                "❌ An error occurred while processing your tip. Please try again later."
            )
    
    async def _process_tip(self, update: Update, creator_username: str, amount: Decimal) -> None:
        """
        Process a tip transaction.
        
        Args:
            update: Telegram update object
            creator_username: Creator's username
            amount: Tip amount
        """
        session = self.session_factory()
        try:
            supporter_telegram_id = update.effective_user.id
            supporter_username = update.effective_user.username
            
            # Get or create supporter
            supporter = session.query(Supporter).filter_by(
                telegram_id=supporter_telegram_id
            ).first()
            
            if not supporter:
                supporter = Supporter(
                    telegram_id=supporter_telegram_id,
                    username=supporter_username
                )
                session.add(supporter)
                session.flush()
            
            # Find creator by username
            creator = session.query(Creator).filter_by(
                username=creator_username
            ).first()
            
            if not creator:
                await update.message.reply_text(
                    f"❌ Creator @{creator_username} not found. "
                    f"They need to register first with `/register <hathor_address>`",
                    parse_mode='Markdown'
                )
                return
            
            # Create tip queue entry
            tip_queue = TipQueue(
                supporter_id=supporter.id,
                creator_id=creator.id,
                amount=amount,
                status='pending'
            )
            session.add(tip_queue)
            session.commit()
            
            # Send confirmation
            await update.message.reply_text(
                f"✅ *Tip Queued!*\n\n"
                f"💰 Amount: {amount} HTR\n"
                f"👤 To: @{creator_username}\n"
                f"⏱️ Your tip will be processed in the next batch (within 60 seconds)\n\n"
                f"Thank you for supporting creators! 🎉",
                parse_mode='Markdown'
            )
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error processing tip: {e}")
            await update.message.reply_text(
                "❌ Failed to queue your tip. Please try again later."
            )
        finally:
            session.close()
    
    async def register_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /register command for creators.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        try:
            if not context.args or len(context.args) != 1:
                await update.message.reply_text(
                    "❌ Usage: `/register <hathor_address>`\n"
                    "Example: `/register HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp`",
                    parse_mode='Markdown'
                )
                return
            
            hathor_address = context.args[0]
            
            # Validate Hathor address
            if not await self.hathor_client.validate_address(hathor_address):
                await update.message.reply_text(
                    "❌ Invalid Hathor address format. Please check and try again.",
                    parse_mode='Markdown'
                )
                return
            
            session = self.session_factory()
            try:
                telegram_id = update.effective_user.id
                username = update.effective_user.username
                
                # Check if already registered
                existing_creator = session.query(Creator).filter_by(
                    telegram_id=telegram_id
                ).first()
                
                if existing_creator:
                    await update.message.reply_text(
                        f"✅ You're already registered!\n\n"
                        f"👤 Username: @{existing_creator.username}\n"
                        f"💳 Address: `{existing_creator.hathor_address}`\n"
                        f"💰 Total Received: {existing_creator.total_received} HTR",
                        parse_mode='Markdown'
                    )
                    return
                
                # Check if address already used
                existing_address = session.query(Creator).filter_by(
                    hathor_address=hathor_address
                ).first()
                
                if existing_address:
                    await update.message.reply_text(
                        "❌ This Hathor address is already registered by another user.",
                        parse_mode='Markdown'
                    )
                    return
                
                # Create new creator
                creator = Creator(
                    telegram_id=telegram_id,
                    username=username,
                    hathor_address=hathor_address
                )
                session.add(creator)
                session.commit()
                
                await update.message.reply_text(
                    f"🎉 *Registration Successful!*\n\n"
                    f"👤 Username: @{username}\n"
                    f"💳 Address: `{hathor_address}`\n\n"
                    f"You can now receive tips! Others can tip you with:\n"
                    f"`/tip @{username} <amount>`",
                    parse_mode='Markdown'
                )
                
            except Exception as e:
                session.rollback()
                logger.error(f"Error registering creator: {e}")
                await update.message.reply_text(
                    "❌ Registration failed. Please try again later."
                )
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Error in register command: {e}")
            await update.message.reply_text(
                "❌ An error occurred during registration. Please try again later."
            )
    
    async def leaderboard_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /leaderboard command.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        try:
            # Get leaderboards
            top_creators = await self.leaderboard_manager.get_top_creators(limit=10)
            top_supporters = await self.leaderboard_manager.get_top_supporters(limit=10)
            
            # Format creator leaderboard
            creator_text = "🏆 *Top Creators*\n\n"
            for i, creator in enumerate(top_creators, 1):
                emoji = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i}."
                creator_text += f"{emoji} @{creator['username']} - {creator['total_received']} HTR\n"
            
            if not top_creators:
                creator_text += "No creators with tips yet!\n"
            
            # Format supporter leaderboard
            supporter_text = "\n💝 *Top Supporters*\n\n"
            for i, supporter in enumerate(top_supporters, 1):
                emoji = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i}."
                username = supporter['username'] or "Anonymous"
                supporter_text += f"{emoji} @{username} - {supporter['total_tipped']} HTR\n"
            
            if not top_supporters:
                supporter_text += "No supporters yet!\n"
            
            leaderboard_text = creator_text + supporter_text
            
            await update.message.reply_text(
                leaderboard_text,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error in leaderboard command: {e}")
            await update.message.reply_text(
                "❌ Failed to fetch leaderboard. Please try again later."
            )
    
    async def my_tips_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /mytips command.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        try:
            session = self.session_factory()
            try:
                telegram_id = update.effective_user.id
                
                # Get user stats
                supporter = session.query(Supporter).filter_by(
                    telegram_id=telegram_id
                ).first()
                
                creator = session.query(Creator).filter_by(
                    telegram_id=telegram_id
                ).first()
                
                # Build response
                response = "📊 *Your Tip Summary*\n\n"
                
                if supporter:
                    response += f"💸 *Tips Sent:* {supporter.total_tipped} HTR\n"
                else:
                    response += "💸 *Tips Sent:* 0 HTR\n"
                
                if creator:
                    response += f"💰 *Tips Received:* {creator.total_received} HTR\n"
                    response += f"💳 *Your Address:* `{creator.hathor_address}`\n"
                else:
                    response += "💰 *Tips Received:* 0 HTR\n"
                    response += "\n🔗 Want to receive tips? Use `/register <hathor_address>`"
                
                await update.message.reply_text(
                    response,
                    parse_mode='Markdown'
                )
                
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Error in my_tips command: {e}")
            await update.message.reply_text(
                "❌ Failed to fetch your tip history. Please try again later."
            )
    
    async def balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /balance command.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        await update.message.reply_text(
            "💡 *Balance Information*\n\n"
            "Tap2Tip uses a queue-based system. Your tips are:\n"
            "• Queued instantly when you send them\n"
            "• Processed in batches every 60 seconds\n"
            "• Settled on-chain automatically\n\n"
            "Use `/mytips` to see your tip summary!",
            parse_mode='Markdown'
        )
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle errors in bot operations.
        
        Args:
            update: Telegram update object
            context: Telegram context object
        """
        logger.error(f"Update {update} caused error {context.error}")
        
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "❌ An unexpected error occurred. Please try again later."
            )


def create_telegram_bot(
    token: str,
    session_factory,
    hathor_client: HathorClient,
    leaderboard_manager: LeaderboardManager,
    min_tip_amount: Decimal = Decimal("1"),
    max_tip_amount: Decimal = Decimal("1000")
) -> TelegramBot:
    """
    Create and configure Telegram bot.
    
    Args:
        token: Telegram bot token
        session_factory: SQLAlchemy session factory
        hathor_client: Hathor blockchain client
        leaderboard_manager: Leaderboard management instance
        min_tip_amount: Minimum allowed tip amount
        max_tip_amount: Maximum allowed tip amount
        
    Returns:
        Configured TelegramBot instance
    """
    return TelegramBot(
        token=token,
        session_factory=session_factory,
        hathor_client=hathor_client,
        leaderboard_manager=leaderboard_manager,
        min_tip_amount=min_tip_amount,
        max_tip_amount=max_tip_amount
    )
