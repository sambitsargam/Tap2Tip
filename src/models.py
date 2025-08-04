"""
Database models for Tap2Tip application.

This module defines SQLAlchemy models for managing creators, supporters,
tip queues, and tip records in the P2P tipping system.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger, Column, DateTime, ForeignKey, Integer, 
    Numeric, String, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()


class Creator(Base):
    """
    Represents a content creator who can receive tips.
    
    Attributes:
        id: Primary key
        telegram_id: Telegram user ID
        username: Telegram username (optional)
        hathor_address: Hathor wallet address for receiving tips
        total_received: Total amount received in HTR
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """
    __tablename__ = 'creators'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    hathor_address = Column(String(255), nullable=False)
    total_received = Column(Numeric(precision=18, scale=8), default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    received_tips = relationship("TipRecord", foreign_keys="TipRecord.creator_id", back_populates="creator")
    queued_tips = relationship("TipQueue", foreign_keys="TipQueue.creator_id", back_populates="creator")


class Supporter(Base):
    """
    Represents a supporter who can send tips to creators.
    
    Attributes:
        id: Primary key
        telegram_id: Telegram user ID
        username: Telegram username (optional)
        total_tipped: Total amount tipped in HTR
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """
    __tablename__ = 'supporters'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    total_tipped = Column(Numeric(precision=18, scale=8), default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    sent_tips = relationship("TipRecord", foreign_keys="TipRecord.supporter_id", back_populates="supporter")
    queued_tips = relationship("TipQueue", foreign_keys="TipQueue.supporter_id", back_populates="supporter")


class TipQueue(Base):
    """
    Represents pending tips waiting for batch processing.
    
    Attributes:
        id: Primary key
        supporter_id: Foreign key to Supporter
        creator_id: Foreign key to Creator
        amount: Tip amount in HTR
        status: Processing status (pending, processing, sent, failed)
        tx_hash: Transaction hash after submission
        created_at: Tip creation timestamp
        processed_at: Processing completion timestamp
    """
    __tablename__ = 'tip_queue'
    
    id = Column(Integer, primary_key=True)
    supporter_id = Column(Integer, ForeignKey('supporters.id'), nullable=False)
    creator_id = Column(Integer, ForeignKey('creators.id'), nullable=False)
    amount = Column(Numeric(precision=18, scale=8), nullable=False)
    status = Column(String(50), default='pending', index=True)
    tx_hash = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=func.now())
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    supporter = relationship("Supporter", foreign_keys=[supporter_id], back_populates="queued_tips")
    creator = relationship("Creator", foreign_keys=[creator_id], back_populates="queued_tips")


class TipRecord(Base):
    """
    Represents completed tip transactions.
    
    Attributes:
        id: Primary key
        supporter_id: Foreign key to Supporter
        creator_id: Foreign key to Creator
        amount: Tip amount in HTR
        tx_hash: Hathor transaction hash
        block_height: Block height when confirmed
        created_at: Record creation timestamp
        confirmed_at: Transaction confirmation timestamp
    """
    __tablename__ = 'tip_records'
    
    id = Column(Integer, primary_key=True)
    supporter_id = Column(Integer, ForeignKey('supporters.id'), nullable=False)
    creator_id = Column(Integer, ForeignKey('creators.id'), nullable=False)
    amount = Column(Numeric(precision=18, scale=8), nullable=False)
    tx_hash = Column(String(255), nullable=False, index=True)
    block_height = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    confirmed_at = Column(DateTime, nullable=True)
    
    # Relationships
    supporter = relationship("Supporter", foreign_keys=[supporter_id], back_populates="sent_tips")
    creator = relationship("Creator", foreign_keys=[creator_id], back_populates="received_tips")


def create_database_engine(database_url: str):
    """
    Create and configure database engine.
    
    Args:
        database_url: PostgreSQL connection URL
        
    Returns:
        SQLAlchemy engine instance
    """
    engine = create_engine(
        database_url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        echo=False
    )
    return engine


def create_session_factory(engine):
    """
    Create session factory for database operations.
    
    Args:
        engine: SQLAlchemy engine instance
        
    Returns:
        Session factory
    """
    return sessionmaker(bind=engine)


def init_database(engine):
    """
    Initialize database tables.
    
    Args:
        engine: SQLAlchemy engine instance
    """
    Base.metadata.create_all(engine)
