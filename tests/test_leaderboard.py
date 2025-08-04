"""
Tests for the leaderboard management module.
"""

import pytest
import time
from unittest.mock import MagicMock
from decimal import Decimal

from src.leaderboard import LeaderboardManager, create_leaderboard_manager
from src.models import Creator, Supporter, TipRecord


class TestLeaderboardManager:
    """Test cases for LeaderboardManager functionality."""
    
    @pytest.fixture
    def leaderboard_manager(self, test_database):
        """Create a LeaderboardManager instance for testing."""
        return LeaderboardManager(test_database, cache_ttl=1)
    
    @pytest.fixture
    def sample_tip_records(self, test_database, sample_creator, sample_supporter):
        """Create sample tip records for testing."""
        session = test_database()
        try:
            # Create additional creators and supporters
            creator2 = Creator(
                telegram_id=67890,
                username="creator2",
                hathor_address="HC8x5k5eCdGaCNiMGrGdLDfT0Q4y3z2w2Nq",
                total_received=Decimal("50")
            )
            supporter2 = Supporter(
                telegram_id=11111,
                username="supporter2",
                total_tipped=Decimal("25")
            )
            session.add_all([creator2, supporter2])
            session.flush()
            
            # Create tip records
            records = [
                TipRecord(
                    supporter_id=sample_supporter.id,
                    creator_id=sample_creator.id,
                    amount=Decimal("100"),
                    tx_hash="hash1"
                ),
                TipRecord(
                    supporter_id=supporter2.id,
                    creator_id=sample_creator.id,
                    amount=Decimal("50"),
                    tx_hash="hash2"
                ),
                TipRecord(
                    supporter_id=sample_supporter.id,
                    creator_id=creator2.id,
                    amount=Decimal("75"),
                    tx_hash="hash3"
                )
            ]
            session.add_all(records)
            session.commit()
            return records
        finally:
            session.close()
    
    @pytest.mark.asyncio
    async def test_get_top_creators(self, leaderboard_manager, sample_tip_records):
        """Test getting top creators."""
        top_creators = await leaderboard_manager.get_top_creators(limit=2)
        
        assert len(top_creators) == 2
        assert top_creators[0]['total_received'] == Decimal("150")  # creator1: 100+50
        assert top_creators[1]['total_received'] == Decimal("75")   # creator2: 75
    
    @pytest.mark.asyncio
    async def test_get_top_supporters(self, leaderboard_manager, sample_tip_records):
        """Test getting top supporters."""
        top_supporters = await leaderboard_manager.get_top_supporters(limit=2)
        
        assert len(top_supporters) == 2
        assert top_supporters[0]['total_tipped'] == Decimal("175")  # supporter1: 100+75
        assert top_supporters[1]['total_tipped'] == Decimal("50")   # supporter2: 50
    
    @pytest.mark.asyncio
    async def test_cache_functionality(self, leaderboard_manager, sample_tip_records):
        """Test caching functionality."""
        # First call should hit database
        result1 = await leaderboard_manager.get_top_creators(limit=5)
        
        # Second call should use cache
        result2 = await leaderboard_manager.get_top_creators(limit=5)
        
        assert result1 == result2
        
        # Wait for cache to expire
        time.sleep(1.1)
        
        # This should hit database again
        result3 = await leaderboard_manager.get_top_creators(limit=5)
        assert result3 == result1  # Data should be same
    
    @pytest.mark.asyncio
    async def test_empty_leaderboards(self, test_database):
        """Test leaderboards with no data."""
        manager = LeaderboardManager(test_database, cache_ttl=1)
        
        top_creators = await manager.get_top_creators(limit=10)
        top_supporters = await manager.get_top_supporters(limit=10)
        
        assert top_creators == []
        assert top_supporters == []
    
    def test_invalidate_cache(self, leaderboard_manager):
        """Test cache invalidation."""
        # Set some fake cache data
        leaderboard_manager._cache = {
            'creators_data': (['test'], time.time()),
            'supporters_data': (['test'], time.time())
        }
        
        # Invalidate cache
        leaderboard_manager.invalidate_cache()
        
        # Cache should be empty
        assert leaderboard_manager._cache == {}
    
    @pytest.mark.asyncio
    async def test_get_creator_stats(self, leaderboard_manager, sample_tip_records):
        """Test getting specific creator stats."""
        stats = await leaderboard_manager.get_creator_stats("testcreator")
        
        assert stats is not None
        assert stats['total_received'] == Decimal("150")
        assert stats['tip_count'] == 2
    
    @pytest.mark.asyncio
    async def test_get_creator_stats_not_found(self, leaderboard_manager):
        """Test getting stats for non-existent creator."""
        stats = await leaderboard_manager.get_creator_stats("nonexistent")
        assert stats is None
    
    @pytest.mark.asyncio
    async def test_get_supporter_stats(self, leaderboard_manager, sample_tip_records):
        """Test getting specific supporter stats."""
        stats = await leaderboard_manager.get_supporter_stats("testsupporter")
        
        assert stats is not None
        assert stats['total_tipped'] == Decimal("175")
        assert stats['tip_count'] == 2
    
    @pytest.mark.asyncio
    async def test_get_supporter_stats_not_found(self, leaderboard_manager):
        """Test getting stats for non-existent supporter."""
        stats = await leaderboard_manager.get_supporter_stats("nonexistent")
        assert stats is None


def test_create_leaderboard_manager():
    """Test LeaderboardManager factory function."""
    mock_session_factory = MagicMock()
    
    manager = create_leaderboard_manager(
        session_factory=mock_session_factory,
        cache_ttl=60
    )
    
    assert isinstance(manager, LeaderboardManager)
    assert manager.session_factory == mock_session_factory
    assert manager.cache_ttl == 60
