"""
NFT Badge Nano Contract for Tap2Tip application.

This module implements a Hathor Nano Contract for minting "Top Supporter" badges
as NFTs when supporters cross certain tipping thresholds.
"""

import logging
from typing import Dict, List, Optional
from decimal import Decimal

logger = logging.getLogger(__name__)


class BadgeContract:
    """
    Nano Contract for minting supporter badges as NFTs.
    
    This contract tracks supporter achievements and mints NFT badges
    when they reach certain milestones.
    """
    
    # Badge tier thresholds (in HTR)
    BADGE_TIERS = {
        'bronze': Decimal('10'),
        'silver': Decimal('50'),
        'gold': Decimal('100'),
        'platinum': Decimal('500'),
        'diamond': Decimal('1000')
    }
    
    def __init__(self, contract_address: str):
        """
        Initialize badge contract.
        
        Args:
            contract_address: Hathor contract address
        """
        self.contract_address = contract_address
        self.minted_badges = {}  # Track minted badges per user
    
    async def check_badge_eligibility(
        self, 
        supporter_telegram_id: int, 
        total_tipped: Decimal
    ) -> List[str]:
        """
        Check which badges a supporter is eligible for.
        
        Args:
            supporter_telegram_id: Supporter's Telegram ID
            total_tipped: Total amount tipped by supporter
            
        Returns:
            List of badge tiers the supporter is eligible for
        """
        eligible_badges = []
        
        for tier, threshold in self.BADGE_TIERS.items():
            if total_tipped >= threshold:
                eligible_badges.append(tier)
        
        return eligible_badges
    
    async def mint_badge(
        self, 
        supporter_telegram_id: int, 
        badge_tier: str, 
        supporter_username: Optional[str] = None
    ) -> Dict:
        """
        Mint a badge NFT for a supporter.
        
        Args:
            supporter_telegram_id: Supporter's Telegram ID
            badge_tier: Badge tier to mint
            supporter_username: Supporter's username (optional)
            
        Returns:
            Dictionary with minting result
        """
        try:
            # Check if badge already minted
            user_badges = self.minted_badges.get(supporter_telegram_id, set())
            if badge_tier in user_badges:
                return {
                    'success': False,
                    'error': f'Badge {badge_tier} already minted for user'
                }
            
            # Validate badge tier
            if badge_tier not in self.BADGE_TIERS:
                return {
                    'success': False,
                    'error': f'Invalid badge tier: {badge_tier}'
                }
            
            # Create badge metadata
            badge_metadata = self._create_badge_metadata(
                badge_tier, supporter_telegram_id, supporter_username
            )
            
            # TODO: Implement actual Hathor Nano Contract integration
            # This would involve:
            # 1. Creating a transaction with the nano contract
            # 2. Including badge metadata
            # 3. Submitting to Hathor network
            # 4. Getting the NFT token ID
            
            # Placeholder implementation
            nft_token_id = f"badge_{badge_tier}_{supporter_telegram_id}"
            
            # Track minted badge
            if supporter_telegram_id not in self.minted_badges:
                self.minted_badges[supporter_telegram_id] = set()
            self.minted_badges[supporter_telegram_id].add(badge_tier)
            
            logger.info(
                f"Minted {badge_tier} badge for supporter {supporter_telegram_id}: {nft_token_id}"
            )
            
            return {
                'success': True,
                'nft_token_id': nft_token_id,
                'badge_tier': badge_tier,
                'metadata': badge_metadata
            }
            
        except Exception as e:
            logger.error(f"Error minting badge: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_badge_metadata(
        self, 
        badge_tier: str, 
        supporter_telegram_id: int, 
        supporter_username: Optional[str]
    ) -> Dict:
        """
        Create metadata for the badge NFT.
        
        Args:
            badge_tier: Badge tier
            supporter_telegram_id: Supporter's Telegram ID
            supporter_username: Supporter's username (optional)
            
        Returns:
            Badge metadata dictionary
        """
        # Badge descriptions and images
        badge_info = {
            'bronze': {
                'name': 'Bronze Supporter',
                'description': 'Tipped 10+ HTR to creators',
                'image': 'https://tap2tip.com/badges/bronze.png',
                'color': '#CD7F32'
            },
            'silver': {
                'name': 'Silver Supporter',
                'description': 'Tipped 50+ HTR to creators',
                'image': 'https://tap2tip.com/badges/silver.png',
                'color': '#C0C0C0'
            },
            'gold': {
                'name': 'Gold Supporter',
                'description': 'Tipped 100+ HTR to creators',
                'image': 'https://tap2tip.com/badges/gold.png',
                'color': '#FFD700'
            },
            'platinum': {
                'name': 'Platinum Supporter',
                'description': 'Tipped 500+ HTR to creators',
                'image': 'https://tap2tip.com/badges/platinum.png',
                'color': '#E5E4E2'
            },
            'diamond': {
                'name': 'Diamond Supporter',
                'description': 'Tipped 1000+ HTR to creators',
                'image': 'https://tap2tip.com/badges/diamond.png',
                'color': '#B9F2FF'
            }
        }
        
        tier_info = badge_info.get(badge_tier, {})
        
        metadata = {
            'name': tier_info.get('name', f'{badge_tier.title()} Supporter'),
            'description': tier_info.get('description', f'Achieved {badge_tier} supporter status'),
            'image': tier_info.get('image', ''),
            'attributes': [
                {
                    'trait_type': 'Tier',
                    'value': badge_tier.title()
                },
                {
                    'trait_type': 'Platform',
                    'value': 'Tap2Tip'
                },
                {
                    'trait_type': 'Network',
                    'value': 'Hathor'
                },
                {
                    'trait_type': 'Supporter ID',
                    'value': str(supporter_telegram_id)
                }
            ],
            'external_url': 'https://tap2tip.com',
            'background_color': tier_info.get('color', '#000000').replace('#', '')
        }
        
        if supporter_username:
            metadata['attributes'].append({
                'trait_type': 'Username',
                'value': supporter_username
            })
        
        return metadata
    
    async def get_user_badges(self, supporter_telegram_id: int) -> List[str]:
        """
        Get all badges minted for a user.
        
        Args:
            supporter_telegram_id: Supporter's Telegram ID
            
        Returns:
            List of badge tiers minted for the user
        """
        return list(self.minted_badges.get(supporter_telegram_id, set()))
    
    async def process_supporter_badges(
        self, 
        supporter_telegram_id: int, 
        total_tipped: Decimal, 
        supporter_username: Optional[str] = None
    ) -> List[Dict]:
        """
        Process and mint any new badges for a supporter.
        
        Args:
            supporter_telegram_id: Supporter's Telegram ID
            total_tipped: Total amount tipped by supporter
            supporter_username: Supporter's username (optional)
            
        Returns:
            List of newly minted badge results
        """
        try:
            # Get eligible badges
            eligible_badges = await self.check_badge_eligibility(
                supporter_telegram_id, total_tipped
            )
            
            # Get already minted badges
            minted_badges = await self.get_user_badges(supporter_telegram_id)
            
            # Find new badges to mint
            new_badges = [badge for badge in eligible_badges if badge not in minted_badges]
            
            if not new_badges:
                return []
            
            # Mint new badges
            results = []
            for badge_tier in new_badges:
                result = await self.mint_badge(
                    supporter_telegram_id, badge_tier, supporter_username
                )
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Error processing supporter badges: {e}")
            return []
    
    def get_badge_threshold(self, badge_tier: str) -> Optional[Decimal]:
        """
        Get the threshold amount for a badge tier.
        
        Args:
            badge_tier: Badge tier name
            
        Returns:
            Threshold amount or None if invalid tier
        """
        return self.BADGE_TIERS.get(badge_tier)
    
    def get_next_badge_tier(self, current_amount: Decimal) -> Optional[Dict]:
        """
        Get the next badge tier a supporter can achieve.
        
        Args:
            current_amount: Current amount tipped by supporter
            
        Returns:
            Dictionary with next badge info or None if max achieved
        """
        for tier, threshold in self.BADGE_TIERS.items():
            if current_amount < threshold:
                return {
                    'tier': tier,
                    'threshold': threshold,
                    'remaining': threshold - current_amount
                }
        
        return None  # All badges achieved


def create_badge_contract(contract_address: str) -> BadgeContract:
    """
    Create and configure badge contract.
    
    Args:
        contract_address: Hathor contract address
        
    Returns:
        Configured BadgeContract instance
    """
    return BadgeContract(contract_address)
