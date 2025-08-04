"""
Tests for the batch processing tasks module.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from decimal import Decimal
from datetime import datetime

from src.tasks import BatchProcessor, create_batch_processor
from src.models import Creator, Supporter, TipQueue, TipRecord


class TestBatchProcessor:
    """Test cases for BatchProcessor functionality."""
    
    @pytest.fixture
    def mock_hathor_client(self):
        """Create a mock Hathor client."""
        client = AsyncMock()
        client.build_and_sign_transfer.return_value = b"mock_tx_bytes"
        client.submit_transaction.return_value = "mock_tx_hash_123"
        return client
    
    @pytest.fixture
    def mock_leaderboard_manager(self):
        """Create a mock leaderboard manager."""
        manager = MagicMock()
        manager.invalidate_cache = MagicMock()
        return manager
    
    @pytest.fixture
    def batch_processor(self, test_database, mock_hathor_client, mock_leaderboard_manager):
        """Create a BatchProcessor instance for testing."""
        return BatchProcessor(
            session_factory=test_database,
            hathor_client=mock_hathor_client,
            leaderboard_manager=mock_leaderboard_manager,
            batch_interval_seconds=1,
            max_batch_size=10
        )
    
    @pytest.fixture
    def sample_tips(self, test_database, sample_creator, sample_supporter):
        """Create sample tips for testing."""
        session = test_database()
        try:
            # Create multiple tips
            tips = []
            for i in range(3):
                tip = TipQueue(
                    supporter_id=sample_supporter.id,
                    creator_id=sample_creator.id,
                    amount=Decimal(f"{10 + i}"),
                    status='pending'
                )
                session.add(tip)
                tips.append(tip)
            
            session.commit()
            return tips
        finally:
            session.close()
    
    @pytest.mark.asyncio
    async def test_process_tips_success(
        self, 
        batch_processor, 
        sample_tips, 
        test_database,
        mock_hathor_client
    ):
        """Test successful tip processing."""
        await batch_processor.process_tips()
        
        # Verify transaction was built and submitted
        mock_hathor_client.build_and_sign_transfer.assert_called_once()
        mock_hathor_client.submit_transaction.assert_called_once_with(b"mock_tx_bytes")
        
        # Verify tips were updated
        session = test_database()
        try:
            processed_tips = session.query(TipQueue).filter(
                TipQueue.status == 'sent'
            ).all()
            assert len(processed_tips) == 3
            
            for tip in processed_tips:
                assert tip.tx_hash == "mock_tx_hash_123"
                assert tip.processed_at is not None
        finally:
            session.close()
    
    @pytest.mark.asyncio
    async def test_process_tips_no_pending(self, batch_processor):
        """Test processing when no pending tips exist."""
        await batch_processor.process_tips()
        
        # Should complete without errors
        assert True
    
    @pytest.mark.asyncio
    async def test_process_tips_hathor_error(
        self, 
        batch_processor, 
        sample_tips, 
        test_database,
        mock_hathor_client
    ):
        """Test tip processing with Hathor client error."""
        # Configure mock to raise exception
        mock_hathor_client.build_and_sign_transfer.side_effect = Exception("Network error")
        
        await batch_processor.process_tips()
        
        # Verify tips remain pending
        session = test_database()
        try:
            pending_tips = session.query(TipQueue).filter(
                TipQueue.status == 'pending'
            ).all()
            assert len(pending_tips) == 3
        finally:
            session.close()
    
    @pytest.mark.asyncio
    async def test_group_tips_by_creator(self, batch_processor, test_database, sample_tips):
        """Test grouping tips by creator."""
        session = test_database()
        try:
            tips = session.query(TipQueue).all()
            grouped = batch_processor._group_tips_by_creator(session, tips)
            
            assert len(grouped) == 1  # All tips for same creator
            creator_id = list(grouped.keys())[0]
            assert grouped[creator_id]['total_amount'] == Decimal("33")  # 10+11+12
            assert len(grouped[creator_id]['tips']) == 3
        finally:
            session.close()
    
    def test_start_stop_scheduler(self, batch_processor):
        """Test scheduler start and stop."""
        assert not batch_processor.scheduler.running
        
        batch_processor.start_scheduler()
        assert batch_processor.scheduler.running
        
        batch_processor.stop_scheduler()
        assert not batch_processor.scheduler.running
    
    @patch.dict('os.environ', {'HATHOR_WIF': 'test_wif_key'})
    def test_get_wallet_wif(self, batch_processor):
        """Test wallet WIF retrieval."""
        wif = batch_processor._get_wallet_wif()
        assert wif == 'test_wif_key'
    
    def test_get_wallet_wif_missing(self, batch_processor):
        """Test wallet WIF retrieval when environment variable missing."""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="HATHOR_WIF"):
                batch_processor._get_wallet_wif()


def test_create_batch_processor():
    """Test BatchProcessor factory function."""
    mock_session_factory = MagicMock()
    mock_hathor_client = MagicMock()
    mock_leaderboard_manager = MagicMock()
    
    processor = create_batch_processor(
        session_factory=mock_session_factory,
        hathor_client=mock_hathor_client,
        leaderboard_manager=mock_leaderboard_manager,
        batch_interval_seconds=30
    )
    
    assert isinstance(processor, BatchProcessor)
    assert processor.session_factory == mock_session_factory
    assert processor.hathor_client == mock_hathor_client
    assert processor.leaderboard_manager == mock_leaderboard_manager
    assert processor.batch_interval_seconds == 30
