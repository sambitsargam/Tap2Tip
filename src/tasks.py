"""
Batch processing tasks for Tap2Tip application.

This module implements the APScheduler-based task system for processing
queued tips and settling them on the Hathor blockchain.
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Tuple
from collections import defaultdict

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import and_
from sqlalchemy.orm import Session

from .models import Creator, Supporter, TipQueue, TipRecord
from .hathor_client import HathorClient
from .leaderboard import LeaderboardManager

logger = logging.getLogger(__name__)


class BatchProcessor:
    """
    Processes queued tips in batches and settles them on-chain.
    """
    
    def __init__(
        self,
        session_factory,
        hathor_client: HathorClient,
        leaderboard_manager: LeaderboardManager,
        batch_interval_seconds: int = 60,
        max_batch_size: int = 100
    ):
        """
        Initialize batch processor.
        
        Args:
            session_factory: SQLAlchemy session factory
            hathor_client: Hathor blockchain client
            leaderboard_manager: Leaderboard management instance
            batch_interval_seconds: Interval between batch processing
            max_batch_size: Maximum tips to process per batch
        """
        self.session_factory = session_factory
        self.hathor_client = hathor_client
        self.leaderboard_manager = leaderboard_manager
        self.batch_interval_seconds = batch_interval_seconds
        self.max_batch_size = max_batch_size
        
        self.scheduler = AsyncIOScheduler()
        self.is_running = False
    
    def start_scheduler(self) -> None:
        """
        Start the batch processing scheduler.
        """
        if self.is_running:
            logger.warning("Scheduler is already running")
            return
        
        # Add the main processing job
        self.scheduler.add_job(
            func=self.process_tips,
            trigger=IntervalTrigger(seconds=self.batch_interval_seconds),
            id='process_tips',
            name='Process Tips Batch',
            max_instances=1,
            coalesce=True,
            misfire_grace_time=30
        )
        
        # Add cleanup job (runs every hour)
        self.scheduler.add_job(
            func=self.cleanup_old_records,
            trigger=IntervalTrigger(hours=1),
            id='cleanup_records',
            name='Cleanup Old Records',
            max_instances=1,
            coalesce=True
        )
        
        # Add leaderboard update job (runs every 5 minutes)
        self.scheduler.add_job(
            func=self.update_leaderboards,
            trigger=IntervalTrigger(minutes=5),
            id='update_leaderboards',
            name='Update Leaderboards',
            max_instances=1,
            coalesce=True
        )
        
        self.scheduler.start()
        self.is_running = True
        logger.info(f"Batch processor started with {self.batch_interval_seconds}s interval")
    
    def stop_scheduler(self) -> None:
        """
        Stop the batch processing scheduler.
        """
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return
        
        self.scheduler.shutdown(wait=True)
        self.is_running = False
        logger.info("Batch processor stopped")
    
    async def process_tips(self) -> None:
        """
        Main batch processing function.
        
        This function:
        1. Fetches pending tips from the queue
        2. Groups tips by creator
        3. Creates batched transactions
        4. Submits to Hathor network
        5. Updates tip records
        """
        session = self.session_factory()
        try:
            logger.info("Starting tip batch processing")
            
            # Fetch pending tips
            pending_tips = session.query(TipQueue).filter(
                TipQueue.status == 'pending'
            ).limit(self.max_batch_size).all()
            
            if not pending_tips:
                logger.debug("No pending tips to process")
                return
            
            logger.info(f"Processing {len(pending_tips)} pending tips")
            
            # Mark tips as processing
            tip_ids = [tip.id for tip in pending_tips]
            session.query(TipQueue).filter(
                TipQueue.id.in_(tip_ids)
            ).update({
                'status': 'processing',
                'processed_at': datetime.utcnow()
            }, synchronize_session=False)
            session.commit()
            
            # Group tips by creator
            creator_batches = self._group_tips_by_creator(session, pending_tips)
            
            # Process each creator batch
            successful_tips = []
            failed_tips = []
            
            for creator_id, tips_info in creator_batches.items():
                try:
                    result = await self._process_creator_batch(
                        session, creator_id, tips_info
                    )
                    if result['success']:
                        successful_tips.extend(result['tips'])
                    else:
                        failed_tips.extend(result['tips'])
                except Exception as e:
                    logger.error(f"Error processing batch for creator {creator_id}: {e}")
                    failed_tips.extend(tips_info['tips'])
            
            # Update tip statuses
            await self._update_tip_statuses(session, successful_tips, failed_tips)
            
            # Update user totals
            await self._update_user_totals(session, successful_tips)
            
            logger.info(
                f"Batch processing completed: {len(successful_tips)} successful, "
                f"{len(failed_tips)} failed"
            )
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error in batch processing: {e}")
        finally:
            session.close()
    
    def _group_tips_by_creator(
        self, 
        session: Session, 
        tips: List[TipQueue]
    ) -> Dict[int, Dict]:
        """
        Group tips by creator for batching.
        
        Args:
            session: Database session
            tips: List of TipQueue objects
            
        Returns:
            Dictionary with creator_id as key and batch info as value
        """
        batches = defaultdict(lambda: {
            'total_amount': Decimal('0'),
            'tips': [],
            'creator': None
        })
        
        for tip in tips:
            # Get creator info if not already fetched
            if batches[tip.creator_id]['creator'] is None:
                creator = session.query(Creator).filter(
                    Creator.id == tip.creator_id
                ).first()
                batches[tip.creator_id]['creator'] = creator
            
            batches[tip.creator_id]['total_amount'] += tip.amount
            batches[tip.creator_id]['tips'].append(tip)
        
        return dict(batches)
    
    async def _process_creator_batch(
        self, 
        session: Session, 
        creator_id: int, 
        batch_info: Dict
    ) -> Dict:
        """
        Process a batch of tips for a single creator.
        
        Args:
            session: Database session
            creator_id: Creator ID
            batch_info: Batch information with tips and total amount
            
        Returns:
            Dictionary with success status and processed tips
        """
        try:
            creator = batch_info['creator']
            total_amount = batch_info['total_amount']
            tips = batch_info['tips']
            
            if not creator:
                logger.error(f"Creator {creator_id} not found")
                return {'success': False, 'tips': tips}
            
            logger.info(
                f"Processing batch for creator @{creator.username}: "
                f"{total_amount} HTR from {len(tips)} tips"
            )
            
            # Create transaction recipients
            recipients = [(creator.hathor_address, total_amount)]
            
            # Build and sign transaction
            tx_bytes = await self.hathor_client.build_and_sign_transfer(
                wif=self._get_wallet_wif(),  # This should come from config
                recipients=recipients
            )
            
            # Submit transaction
            tx_hash = await self.hathor_client.submit_transaction(tx_bytes)
            
            logger.info(f"Transaction submitted for creator {creator_id}: {tx_hash}")
            
            # Update tips with transaction hash
            for tip in tips:
                tip.tx_hash = tx_hash
                tip.status = 'sent'
            
            return {'success': True, 'tips': tips, 'tx_hash': tx_hash}
            
        except Exception as e:
            logger.error(f"Error processing creator batch {creator_id}: {e}")
            return {'success': False, 'tips': tips}
    
    def _get_wallet_wif(self) -> str:
        """
        Get the wallet WIF from environment/config.
        
        Returns:
            Wallet Import Format private key
            
        Note:
            In production, this should be securely managed
        """
        # TODO: Implement secure WIF retrieval from environment
        import os
        return os.getenv('HATHOR_WIF', 'placeholder_wif')
    
    async def _update_tip_statuses(
        self, 
        session: Session, 
        successful_tips: List[TipQueue], 
        failed_tips: List[TipQueue]
    ) -> None:
        """
        Update tip queue statuses and create tip records.
        
        Args:
            session: Database session
            successful_tips: Successfully processed tips
            failed_tips: Failed tips
        """
        try:
            # Create tip records for successful tips
            for tip in successful_tips:
                tip_record = TipRecord(
                    supporter_id=tip.supporter_id,
                    creator_id=tip.creator_id,
                    amount=tip.amount,
                    tx_hash=tip.tx_hash
                )
                session.add(tip_record)
            
            # Mark failed tips
            for tip in failed_tips:
                tip.status = 'failed'
            
            session.commit()
            
            # Clear leaderboard cache to reflect new data
            self.leaderboard_manager.clear_cache()
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error updating tip statuses: {e}")
            raise
    
    async def _update_user_totals(
        self, 
        session: Session, 
        successful_tips: List[TipQueue]
    ) -> None:
        """
        Update user total amounts.
        
        Args:
            session: Database session
            successful_tips: Successfully processed tips
        """
        try:
            # Group amounts by user
            creator_amounts = defaultdict(Decimal)
            supporter_amounts = defaultdict(Decimal)
            
            for tip in successful_tips:
                creator_amounts[tip.creator_id] += tip.amount
                supporter_amounts[tip.supporter_id] += tip.amount
            
            # Update creator totals
            for creator_id, amount in creator_amounts.items():
                creator = session.query(Creator).filter(
                    Creator.id == creator_id
                ).first()
                if creator:
                    creator.total_received += amount
            
            # Update supporter totals
            for supporter_id, amount in supporter_amounts.items():
                supporter = session.query(Supporter).filter(
                    Supporter.id == supporter_id
                ).first()
                if supporter:
                    supporter.total_tipped += amount
            
            session.commit()
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error updating user totals: {e}")
            raise
    
    async def cleanup_old_records(self) -> None:
        """
        Clean up old processed tip queue records.
        
        Removes tip queue records older than 7 days that have been
        successfully processed.
        """
        session = self.session_factory()
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=7)
            
            # Delete old successful tip queue records
            deleted_count = session.query(TipQueue).filter(
                and_(
                    TipQueue.status == 'sent',
                    TipQueue.processed_at < cutoff_date
                )
            ).delete()
            
            session.commit()
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old tip queue records")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error cleaning up old records: {e}")
        finally:
            session.close()
    
    async def update_leaderboards(self) -> None:
        """
        Update leaderboard totals from tip records.
        
        This ensures consistency between tip_records and user totals.
        """
        session = self.session_factory()
        try:
            await self.leaderboard_manager.update_user_totals(session)
            logger.debug("Leaderboard totals updated")
            
        except Exception as e:
            logger.error(f"Error updating leaderboards: {e}")
        finally:
            session.close()
    
    async def process_single_tip(self, tip_id: int) -> bool:
        """
        Process a single tip immediately (for testing/manual processing).
        
        Args:
            tip_id: TipQueue ID to process
            
        Returns:
            True if successful, False otherwise
        """
        session = self.session_factory()
        try:
            tip = session.query(TipQueue).filter(
                TipQueue.id == tip_id
            ).first()
            
            if not tip:
                logger.error(f"Tip {tip_id} not found")
                return False
            
            if tip.status != 'pending':
                logger.error(f"Tip {tip_id} is not pending (status: {tip.status})")
                return False
            
            # Process as single-tip batch
            creator_batches = self._group_tips_by_creator(session, [tip])
            
            for creator_id, tips_info in creator_batches.items():
                result = await self._process_creator_batch(
                    session, creator_id, tips_info
                )
                
                if result['success']:
                    await self._update_tip_statuses(session, result['tips'], [])
                    await self._update_user_totals(session, result['tips'])
                    return True
                else:
                    await self._update_tip_statuses(session, [], result['tips'])
                    return False
            
            return False
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error processing single tip {tip_id}: {e}")
            return False
        finally:
            session.close()


def create_batch_processor(
    session_factory,
    hathor_client: HathorClient,
    leaderboard_manager: LeaderboardManager,
    batch_interval_seconds: int = 60,
    max_batch_size: int = 100
) -> BatchProcessor:
    """
    Create and configure batch processor.
    
    Args:
        session_factory: SQLAlchemy session factory
        hathor_client: Hathor blockchain client
        leaderboard_manager: Leaderboard management instance
        batch_interval_seconds: Interval between batch processing
        max_batch_size: Maximum tips to process per batch
        
    Returns:
        Configured BatchProcessor instance
    """
    return BatchProcessor(
        session_factory=session_factory,
        hathor_client=hathor_client,
        leaderboard_manager=leaderboard_manager,
        batch_interval_seconds=batch_interval_seconds,
        max_batch_size=max_batch_size
    )
