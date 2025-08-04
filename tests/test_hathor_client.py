"""
Tests for Hathor client functionality.
"""

import pytest
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from src.hathor_client import HathorClient


class TestHathorClient:
    """Test cases for Hathor client functionality."""
    
    @pytest.fixture
    def hathor_client(self):
        """Create a HathorClient instance for testing."""
        return HathorClient(
            node_url="https://node1.testnet.hathor.network/v1a/",
            network="testnet"
        )
    
    @pytest.mark.asyncio
    async def test_validate_address_valid(self, hathor_client):
        """Test address validation with valid address."""
        # Mock the decode_address function to not raise exception
        with patch('src.hathor_client.decode_address'):
            result = await hathor_client.validate_address("HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp")
            assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_address_invalid(self, hathor_client):
        """Test address validation with invalid address."""
        # Mock the decode_address function to raise exception
        with patch('src.hathor_client.decode_address', side_effect=Exception("Invalid address")):
            result = await hathor_client.validate_address("invalid_address")
            assert result is False
    
    @pytest.mark.asyncio
    async def test_build_and_sign_transfer_success(self, hathor_client):
        """Test successful transaction building."""
        recipients = [("HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp", Decimal("10.5"))]
        wif = "test_wif"
        
        # Mock the address validation
        with patch('src.hathor_client.decode_address'):
            result = await hathor_client.build_and_sign_transfer(wif, recipients)
            
            # Should return bytes (placeholder in current implementation)
            assert isinstance(result, bytes)
    
    @pytest.mark.asyncio
    async def test_build_and_sign_transfer_no_recipients(self, hathor_client):
        """Test transaction building with no recipients."""
        recipients = []
        wif = "test_wif"
        
        with pytest.raises(ValueError, match="No recipients provided"):
            await hathor_client.build_and_sign_transfer(wif, recipients)
    
    @pytest.mark.asyncio
    async def test_build_and_sign_transfer_invalid_amount(self, hathor_client):
        """Test transaction building with invalid amount."""
        recipients = [("HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp", Decimal("0"))]
        wif = "test_wif"
        
        with patch('src.hathor_client.decode_address'):
            with pytest.raises(ValueError, match="Invalid amount"):
                await hathor_client.build_and_sign_transfer(wif, recipients)
    
    @pytest.mark.asyncio
    async def test_build_and_sign_transfer_invalid_address(self, hathor_client):
        """Test transaction building with invalid address."""
        recipients = [("invalid_address", Decimal("10"))]
        wif = "test_wif"
        
        # Mock decode_address to raise exception for invalid address
        with patch('src.hathor_client.decode_address', side_effect=Exception("Invalid address")):
            with pytest.raises(ValueError, match="Invalid address"):
                await hathor_client.build_and_sign_transfer(wif, recipients)
    
    @pytest.mark.asyncio
    async def test_submit_transaction(self, hathor_client):
        """Test transaction submission."""
        tx_bytes = b"test_transaction_bytes"
        
        result = await hathor_client.submit_transaction(tx_bytes)
        
        # Should return a transaction hash (placeholder in current implementation)
        assert isinstance(result, str)
        assert "placeholder_tx_hash" in result
    
    @pytest.mark.asyncio
    async def test_fetch_transaction_status(self, hathor_client):
        """Test fetching transaction status."""
        tx_hash = "test_tx_hash"
        
        result = await hathor_client.fetch_transaction_status(tx_hash)
        
        # Should return status dictionary
        assert isinstance(result, dict)
        assert "tx_hash" in result
        assert "confirmed" in result
        assert result["tx_hash"] == tx_hash
    
    @pytest.mark.asyncio
    async def test_get_address_balance(self, hathor_client):
        """Test getting address balance."""
        address = "HC7w4j4dBdFZCMhLFqEbKDEsP9Y3x2v1Mp"
        
        result = await hathor_client.get_address_balance(address)
        
        # Should return a Decimal balance
        assert isinstance(result, Decimal)
        assert result >= 0
    
    def test_create_hathor_client(self):
        """Test HathorClient factory function."""
        from src.hathor_client import create_hathor_client
        
        client = create_hathor_client(
            node_url="https://test.node.com",
            network="mainnet"
        )
        
        assert isinstance(client, HathorClient)
        assert client.node_url == "https://test.node.com"
        assert client.network == "mainnet"
