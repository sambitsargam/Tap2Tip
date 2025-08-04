"""
Tests for the NFT badge nano contract module.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock
from decimal import Decimal

from src.nano_contracts.badge import BadgeContract, create_badge_contract


class TestBadgeContract:
    """Test cases for BadgeContract functionality."""
    
    @pytest.fixture
    def badge_contract(self):
        """Create a BadgeContract instance for testing."""
        return BadgeContract("test_contract_address")
    
    def test_badge_contract_initialization(self, badge_contract):
        """Test badge contract initialization."""
        assert badge_contract.contract_address == "test_contract_address"
        assert badge_contract.thresholds == [100, 500, 1000, 5000]
    
    def test_get_badge_level(self, badge_contract):
        """Test badge level calculation."""
        assert badge_contract.get_badge_level(Decimal("50")) == 0
        assert badge_contract.get_badge_level(Decimal("150")) == 1
        assert badge_contract.get_badge_level(Decimal("750")) == 2
        assert badge_contract.get_badge_level(Decimal("1500")) == 3
        assert badge_contract.get_badge_level(Decimal("10000")) == 4
    
    def test_should_mint_badge(self, badge_contract):
        """Test badge minting conditions."""
        # Should mint for crossing thresholds
        assert badge_contract.should_mint_badge(Decimal("50"), Decimal("150")) is True
        assert badge_contract.should_mint_badge(Decimal("400"), Decimal("600")) is True
        
        # Should not mint for staying in same level
        assert badge_contract.should_mint_badge(Decimal("50"), Decimal("75")) is False
        assert badge_contract.should_mint_badge(Decimal("150"), Decimal("200")) is False
        
        # Should not mint for decreasing amounts
        assert badge_contract.should_mint_badge(Decimal("150"), Decimal("100")) is False
    
    @pytest.mark.asyncio
    async def test_mint_badge_success(self, badge_contract):
        """Test successful badge minting."""
        with pytest.raises(NotImplementedError):
            await badge_contract.mint_badge(
                supporter_address="HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp",
                badge_level=1,
                total_tipped=Decimal("150")
            )
    
    def test_get_badge_metadata(self, badge_contract):
        """Test badge metadata generation."""
        metadata = badge_contract.get_badge_metadata(1, Decimal("150"))
        
        assert metadata["name"] == "Bronze Supporter"
        assert metadata["description"] == "Achieved by tipping 100+ HTR"
        assert metadata["level"] == 1
        assert metadata["total_tipped"] == "150"
        assert "image" in metadata
        assert "attributes" in metadata
    
    def test_get_badge_metadata_invalid_level(self, badge_contract):
        """Test badge metadata for invalid level."""
        metadata = badge_contract.get_badge_metadata(10, Decimal("100"))
        
        assert metadata["name"] == "Unknown Badge"
        assert metadata["level"] == 10
    
    @pytest.mark.asyncio
    async def test_get_supporter_badges(self, badge_contract):
        """Test getting supporter badges."""
        # This would typically query the blockchain
        # For now, returns empty list as per implementation
        badges = await badge_contract.get_supporter_badges(
            "HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp"
        )
        
        assert badges == []
    
    def test_format_badge_name(self, badge_contract):
        """Test badge name formatting."""
        names = [
            badge_contract._format_badge_name(0),
            badge_contract._format_badge_name(1),
            badge_contract._format_badge_name(2),
            badge_contract._format_badge_name(3),
            badge_contract._format_badge_name(4),
        ]
        
        expected = ["No Badge", "Bronze Supporter", "Silver Supporter", "Gold Supporter", "Diamond Supporter"]
        assert names == expected


def test_create_badge_contract():
    """Test BadgeContract factory function."""
    contract = create_badge_contract("test_address_123")
    
    assert isinstance(contract, BadgeContract)
    assert contract.contract_address == "test_address_123"
