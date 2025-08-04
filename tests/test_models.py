"""
Tests for the database models.
"""

import pytest
from decimal import Decimal
from datetime import datetime

from src.models import (
    Base, Creator, Supporter, TipQueue, TipRecord,
    create_database_engine, create_session_factory, init_database
)


class TestCreator:
    """Test cases for Creator model."""
    
    def test_creator_creation(self, test_database):
        """Test creating a creator."""
        session = test_database()
        try:
            creator = Creator(
                telegram_id=12345,
                username="testcreator",
                hathor_address="HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp",
                total_received=Decimal("0")
            )
            session.add(creator)
            session.commit()
            
            assert creator.id is not None
            assert creator.telegram_id == 12345
            assert creator.username == "testcreator"
            assert creator.total_received == Decimal("0")
            assert creator.created_at is not None
            assert creator.updated_at is not None
        finally:
            session.close()
    
    def test_creator_relationships(self, test_database, sample_creator, sample_supporter):
        """Test creator relationships."""
        session = test_database()
        try:
            # Create a tip record
            tip_record = TipRecord(
                supporter_id=sample_supporter.id,
                creator_id=sample_creator.id,
                amount=Decimal("10"),
                tx_hash="test_hash"
            )
            session.add(tip_record)
            session.commit()
            
            # Test relationship
            creator = session.query(Creator).filter_by(id=sample_creator.id).first()
            assert len(creator.received_tips) == 1
            assert creator.received_tips[0].amount == Decimal("10")
        finally:
            session.close()
    
    def test_creator_unique_telegram_id(self, test_database):
        """Test that telegram_id is unique for creators."""
        session = test_database()
        try:
            creator1 = Creator(
                telegram_id=12345,
                username="creator1",
                hathor_address="HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp"
            )
            creator2 = Creator(
                telegram_id=12345,
                username="creator2",
                hathor_address="HC8x5k5eCdGaCNiMGrGdLDfT0Q4y3z2w2Nq"
            )
            session.add(creator1)
            session.commit()
            
            session.add(creator2)
            with pytest.raises(Exception):  # Should raise integrity error
                session.commit()
        finally:
            session.rollback()
            session.close()


class TestSupporter:
    """Test cases for Supporter model."""
    
    def test_supporter_creation(self, test_database):
        """Test creating a supporter."""
        session = test_database()
        try:
            supporter = Supporter(
                telegram_id=67890,
                username="testsupporter",
                total_tipped=Decimal("0")
            )
            session.add(supporter)
            session.commit()
            
            assert supporter.id is not None
            assert supporter.telegram_id == 67890
            assert supporter.username == "testsupporter"
            assert supporter.total_tipped == Decimal("0")
        finally:
            session.close()
    
    def test_supporter_relationships(self, test_database, sample_creator, sample_supporter):
        """Test supporter relationships."""
        session = test_database()
        try:
            # Create a tip record
            tip_record = TipRecord(
                supporter_id=sample_supporter.id,
                creator_id=sample_creator.id,
                amount=Decimal("10"),
                tx_hash="test_hash"
            )
            session.add(tip_record)
            session.commit()
            
            # Test relationship
            supporter = session.query(Supporter).filter_by(id=sample_supporter.id).first()
            assert len(supporter.sent_tips) == 1
            assert supporter.sent_tips[0].amount == Decimal("10")
        finally:
            session.close()


class TestTipQueue:
    """Test cases for TipQueue model."""
    
    def test_tip_queue_creation(self, test_database, sample_creator, sample_supporter):
        """Test creating a tip queue entry."""
        session = test_database()
        try:
            tip = TipQueue(
                supporter_id=sample_supporter.id,
                creator_id=sample_creator.id,
                amount=Decimal("15.50"),
                status='pending'
            )
            session.add(tip)
            session.commit()
            
            assert tip.id is not None
            assert tip.amount == Decimal("15.50")
            assert tip.status == 'pending'
            assert tip.created_at is not None
            assert tip.processed_at is None
        finally:
            session.close()
    
    def test_tip_queue_relationships(self, test_database, sample_creator, sample_supporter):
        """Test tip queue relationships."""
        session = test_database()
        try:
            tip = TipQueue(
                supporter_id=sample_supporter.id,
                creator_id=sample_creator.id,
                amount=Decimal("10"),
                status='pending'
            )
            session.add(tip)
            session.commit()
            
            # Test relationships
            assert tip.supporter.telegram_id == sample_supporter.telegram_id
            assert tip.creator.telegram_id == sample_creator.telegram_id
        finally:
            session.close()


class TestTipRecord:
    """Test cases for TipRecord model."""
    
    def test_tip_record_creation(self, test_database, sample_creator, sample_supporter):
        """Test creating a tip record."""
        session = test_database()
        try:
            record = TipRecord(
                supporter_id=sample_supporter.id,
                creator_id=sample_creator.id,
                amount=Decimal("25.75"),
                tx_hash="0x123456789abcdef",
                block_height=12345
            )
            session.add(record)
            session.commit()
            
            assert record.id is not None
            assert record.amount == Decimal("25.75")
            assert record.tx_hash == "0x123456789abcdef"
            assert record.block_height == 12345
            assert record.created_at is not None
        finally:
            session.close()
    
    def test_tip_record_relationships(self, test_database, sample_creator, sample_supporter):
        """Test tip record relationships."""
        session = test_database()
        try:
            record = TipRecord(
                supporter_id=sample_supporter.id,
                creator_id=sample_creator.id,
                amount=Decimal("10"),
                tx_hash="test_hash"
            )
            session.add(record)
            session.commit()
            
            # Test relationships
            assert record.supporter.telegram_id == sample_supporter.telegram_id
            assert record.creator.telegram_id == sample_creator.telegram_id
        finally:
            session.close()


class TestDatabaseUtils:
    """Test cases for database utility functions."""
    
    def test_create_database_engine(self):
        """Test database engine creation."""
        engine = create_database_engine("sqlite:///:memory:")
        assert engine is not None
        assert str(engine.url) == "sqlite:///:memory:"
    
    def test_create_session_factory(self):
        """Test session factory creation."""
        engine = create_database_engine("sqlite:///:memory:")
        session_factory = create_session_factory(engine)
        assert session_factory is not None
        
        # Test that we can create a session
        session = session_factory()
        assert session is not None
        session.close()
    
    def test_init_database(self):
        """Test database initialization."""
        engine = create_database_engine("sqlite:///:memory:")
        
        # Should not raise any exceptions
        init_database(engine)
        
        # Verify tables were created
        assert engine.has_table('creators')
        assert engine.has_table('supporters')
        assert engine.has_table('tip_queue')
        assert engine.has_table('tip_records')
