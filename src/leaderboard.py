"""
Leaderboard management for Tap2Tip application.

This module provides functionality to track and display top creators and supporters
with caching to reduce database load.
"""

import logging
import time
from typing import Dict, List, Optional
from decimal import Decimal

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from .models import Creator, Supporter, TipRecord

logger = logging.getLogger(__name__)


class LeaderboardManager:
    """
    Manages leaderboards for creators and supporters with caching.
    """
    
    def __init__(self, session_factory, cache_ttl: int = 30):
        """
        Initialize leaderboard manager.
        
        Args:
            session_factory: SQLAlchemy session factory
            cache_ttl: Cache time-to-live in seconds
        """
        self.session_factory = session_factory
        self.cache_ttl = cache_ttl
        
        # Cache storage
        self._creator_cache = None
        self._supporter_cache = None
        self._creator_cache_time = 0
        self._supporter_cache_time = 0
    
    async def get_top_creators(self, limit: int = 10) -> List[Dict]:
        """
        Get top creators by total tips received.
        
        Args:
            limit: Maximum number of creators to return
            
        Returns:
            List of creator dictionaries with stats
        """
        current_time = time.time()
        
        # Check cache
        if (self._creator_cache is not None and 
            current_time - self._creator_cache_time < self.cache_ttl):
            return self._creator_cache[:limit]
        
        # Fetch from database
        session = self.session_factory()
        try:
            # Query top creators
            creators = session.query(Creator).filter(
                Creator.total_received > 0
            ).order_by(
                desc(Creator.total_received)
            ).limit(50).all()  # Cache more than requested
            
            # Convert to dictionaries
            creator_list = []
            for creator in creators:
                creator_dict = {
                    'id': creator.id,
                    'username': creator.username,
                    'telegram_id': creator.telegram_id,
                    'total_received': float(creator.total_received),
                    'tip_count': self._get_creator_tip_count(session, creator.id)
                }
                creator_list.append(creator_dict)
            
            # Update cache
            self._creator_cache = creator_list
            self._creator_cache_time = current_time
            
            logger.info(f"Updated creator leaderboard cache with {len(creator_list)} entries")
            
            return creator_list[:limit]
            
        except Exception as e:
            logger.error(f"Error fetching top creators: {e}")
            return []
        finally:
            session.close()
    
    async def get_top_supporters(self, limit: int = 10) -> List[Dict]:
        """
        Get top supporters by total tips sent.
        
        Args:
            limit: Maximum number of supporters to return
            
        Returns:
            List of supporter dictionaries with stats
        """
        current_time = time.time()
        
        # Check cache
        if (self._supporter_cache is not None and 
            current_time - self._supporter_cache_time < self.cache_ttl):
            return self._supporter_cache[:limit]
        
        # Fetch from database
        session = self.session_factory()
        try:
            # Query top supporters
            supporters = session.query(Supporter).filter(
                Supporter.total_tipped > 0
            ).order_by(
                desc(Supporter.total_tipped)
            ).limit(50).all()  # Cache more than requested
            
            # Convert to dictionaries
            supporter_list = []
            for supporter in supporters:
                supporter_dict = {
                    'id': supporter.id,
                    'username': supporter.username,
                    'telegram_id': supporter.telegram_id,
                    'total_tipped': float(supporter.total_tipped),
                    'tip_count': self._get_supporter_tip_count(session, supporter.id)
                }
                supporter_list.append(supporter_dict)
            
            # Update cache
            self._supporter_cache = supporter_list
            self._supporter_cache_time = current_time
            
            logger.info(f"Updated supporter leaderboard cache with {len(supporter_list)} entries")
            
            return supporter_list[:limit]
            
        except Exception as e:
            logger.error(f"Error fetching top supporters: {e}")
            return []
        finally:
            session.close()
    
    def _get_creator_tip_count(self, session: Session, creator_id: int) -> int:
        """
        Get the number of tips received by a creator.
        
        Args:
            session: Database session
            creator_id: Creator ID
            
        Returns:
            Number of tips received
        """
        try:
            count = session.query(func.count(TipRecord.id)).filter(
                TipRecord.creator_id == creator_id
            ).scalar()
            return count or 0
        except Exception as e:
            logger.error(f"Error getting creator tip count: {e}")
            return 0
    
    def _get_supporter_tip_count(self, session: Session, supporter_id: int) -> int:
        """
        Get the number of tips sent by a supporter.
        
        Args:
            session: Database session
            supporter_id: Supporter ID
            
        Returns:
            Number of tips sent
        """
        try:
            count = session.query(func.count(TipRecord.id)).filter(
                TipRecord.supporter_id == supporter_id
            ).scalar()
            return count or 0
        except Exception as e:
            logger.error(f"Error getting supporter tip count: {e}")
            return 0
    
    async def get_user_rank(self, telegram_id: int, user_type: str) -> Optional[Dict]:
        """
        Get a user's rank in the leaderboard.
        
        Args:
            telegram_id: User's Telegram ID
            user_type: 'creator' or 'supporter'
            
        Returns:
            User rank information or None if not found
        """
        try:
            if user_type == 'creator':
                leaderboard = await self.get_top_creators(limit=1000)
                for i, creator in enumerate(leaderboard, 1):
                    if creator['telegram_id'] == telegram_id:
                        return {
                            'rank': i,
                            'total': creator['total_received'],
                            'tip_count': creator['tip_count']
                        }
            elif user_type == 'supporter':
                leaderboard = await self.get_top_supporters(limit=1000)
                for i, supporter in enumerate(leaderboard, 1):
                    if supporter['telegram_id'] == telegram_id:
                        return {
                            'rank': i,
                            'total': supporter['total_tipped'],
                            'tip_count': supporter['tip_count']
                        }
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting user rank: {e}")
            return None
    
    async def get_leaderboard_stats(self) -> Dict:
        """
        Get overall leaderboard statistics.
        
        Returns:
            Dictionary with leaderboard stats
        """
        session = self.session_factory()
        try:
            # Get counts
            creator_count = session.query(func.count(Creator.id)).filter(
                Creator.total_received > 0
            ).scalar()
            
            supporter_count = session.query(func.count(Supporter.id)).filter(
                Supporter.total_tipped > 0
            ).scalar()
            
            # Get totals
            total_tips_amount = session.query(func.sum(TipRecord.amount)).scalar() or Decimal('0')
            total_tips_count = session.query(func.count(TipRecord.id)).scalar() or 0
            
            return {
                'active_creators': creator_count or 0,
                'active_supporters': supporter_count or 0,
                'total_tips_amount': float(total_tips_amount),
                'total_tips_count': total_tips_count,
                'cache_ttl': self.cache_ttl
            }
            
        except Exception as e:
            logger.error(f"Error getting leaderboard stats: {e}")
            return {
                'active_creators': 0,
                'active_supporters': 0,
                'total_tips_amount': 0.0,
                'total_tips_count': 0,
                'cache_ttl': self.cache_ttl
            }
        finally:
            session.close()
    
    def clear_cache(self) -> None:
        """
        Clear all cached leaderboard data.
        """
        self._creator_cache = None
        self._supporter_cache = None
        self._creator_cache_time = 0
        self._supporter_cache_time = 0
        logger.info("Leaderboard cache cleared")
    
    async def update_user_totals(self, session: Session) -> None:
        """
        Update total amounts for all users from tip records.
        
        This method recalculates totals from the tip_records table
        to ensure consistency.
        
        Args:
            session: Database session
        """
        try:
            # Update creator totals
            creator_totals = session.query(
                TipRecord.creator_id,
                func.sum(TipRecord.amount).label('total_received')
            ).group_by(TipRecord.creator_id).all()
            
            for creator_id, total_received in creator_totals:
                session.query(Creator).filter(
                    Creator.id == creator_id
                ).update({'total_received': total_received})
            
            # Update supporter totals
            supporter_totals = session.query(
                TipRecord.supporter_id,
                func.sum(TipRecord.amount).label('total_tipped')
            ).group_by(TipRecord.supporter_id).all()
            
            for supporter_id, total_tipped in supporter_totals:
                session.query(Supporter).filter(
                    Supporter.id == supporter_id
                ).update({'total_tipped': total_tipped})
            
            session.commit()
            
            # Clear cache to force refresh
            self.clear_cache()
            
            logger.info("Updated user totals from tip records")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error updating user totals: {e}")
            raise


def create_leaderboard_manager(session_factory, cache_ttl: int = 30) -> LeaderboardManager:
    """
    Create and configure leaderboard manager.
    
    Args:
        session_factory: SQLAlchemy session factory
        cache_ttl: Cache time-to-live in seconds
        
    Returns:
        Configured LeaderboardManager instance
    """
    return LeaderboardManager(session_factory, cache_ttl)
