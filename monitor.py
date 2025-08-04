#!/usr/bin/env python3
"""
Simple monitoring script for Tap2Tip application metrics.
"""

import asyncio
import os
import time
from datetime import datetime, timedelta
from typing import Dict, Any

from sqlalchemy import create_engine, text, func
from src.models import Creator, Supporter, TipQueue, TipRecord, create_session_factory


class TapToTipMonitor:
    """Monitor for Tap2Tip application metrics."""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        if self.database_url:
            engine = create_engine(self.database_url)
            self.session_factory = create_session_factory(engine)
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get system-level metrics."""
        if not self.database_url:
            return {"error": "Database not configured"}
        
        session = self.session_factory()
        try:
            metrics = {}
            
            # Total counts
            metrics['total_creators'] = session.query(Creator).count()
            metrics['total_supporters'] = session.query(Supporter).count()
            metrics['total_completed_tips'] = session.query(TipRecord).count()
            metrics['pending_tips'] = session.query(TipQueue).filter(
                TipQueue.status == 'pending'
            ).count()
            
            # Volume metrics
            total_volume = session.query(func.sum(TipRecord.amount)).scalar() or 0
            metrics['total_volume_htr'] = float(total_volume)
            
            # Recent activity (last 24 hours)
            yesterday = datetime.utcnow() - timedelta(days=1)
            recent_tips = session.query(TipRecord).filter(
                TipRecord.created_at >= yesterday
            ).count()
            metrics['tips_last_24h'] = recent_tips
            
            recent_volume = session.query(func.sum(TipRecord.amount)).filter(
                TipRecord.created_at >= yesterday
            ).scalar() or 0
            metrics['volume_last_24h_htr'] = float(recent_volume)
            
            # Average tip amount
            avg_tip = session.query(func.avg(TipRecord.amount)).scalar() or 0
            metrics['average_tip_htr'] = float(avg_tip)
            
            return metrics
            
        finally:
            session.close()
    
    def get_top_performers(self, limit: int = 5) -> Dict[str, Any]:
        """Get top performing creators and supporters."""
        if not self.database_url:
            return {"error": "Database not configured"}
        
        session = self.session_factory()
        try:
            # Top creators by volume
            top_creators = session.query(
                Creator.username,
                Creator.total_received
            ).order_by(Creator.total_received.desc()).limit(limit).all()
            
            # Top supporters by volume
            top_supporters = session.query(
                Supporter.username,
                Supporter.total_tipped
            ).order_by(Supporter.total_tipped.desc()).limit(limit).all()
            
            return {
                'top_creators': [
                    {'username': username, 'total_received': float(total)}
                    for username, total in top_creators
                ],
                'top_supporters': [
                    {'username': username, 'total_tipped': float(total)}
                    for username, total in top_supporters
                ]
            }
            
        finally:
            session.close()
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get tip queue status."""
        if not self.database_url:
            return {"error": "Database not configured"}
        
        session = self.session_factory()
        try:
            # Queue statistics by status
            queue_stats = {}
            for status in ['pending', 'processing', 'sent', 'failed']:
                count = session.query(TipQueue).filter(
                    TipQueue.status == status
                ).count()
                queue_stats[f'{status}_tips'] = count
            
            # Oldest pending tip
            oldest_pending = session.query(TipQueue).filter(
                TipQueue.status == 'pending'
            ).order_by(TipQueue.created_at.asc()).first()
            
            if oldest_pending:
                queue_stats['oldest_pending_age_minutes'] = (
                    datetime.utcnow() - oldest_pending.created_at
                ).total_seconds() / 60
            
            return queue_stats
            
        finally:
            session.close()
    
    def print_metrics_report(self):
        """Print a formatted metrics report."""
        print("\n" + "="*60)
        print("TAP2TIP METRICS REPORT")
        print("="*60)
        print(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
        print("-"*60)
        
        # System metrics
        print("📊 SYSTEM METRICS")
        metrics = self.get_system_metrics()
        if "error" not in metrics:
            print(f"Total Creators: {metrics['total_creators']}")
            print(f"Total Supporters: {metrics['total_supporters']}")
            print(f"Completed Tips: {metrics['total_completed_tips']}")
            print(f"Pending Tips: {metrics['pending_tips']}")
            print(f"Total Volume: {metrics['total_volume_htr']:.2f} HTR")
            print(f"Average Tip: {metrics['average_tip_htr']:.2f} HTR")
            print()
            
            print("📈 RECENT ACTIVITY (24h)")
            print(f"Recent Tips: {metrics['tips_last_24h']}")
            print(f"Recent Volume: {metrics['volume_last_24h_htr']:.2f} HTR")
            print()
        else:
            print(f"Error: {metrics['error']}")
            print()
        
        # Queue status
        print("⏳ QUEUE STATUS")
        queue_status = self.get_queue_status()
        if "error" not in queue_status:
            for key, value in queue_status.items():
                if key.endswith('_tips'):
                    status = key.replace('_tips', '').title()
                    print(f"{status} Tips: {value}")
                elif key == 'oldest_pending_age_minutes':
                    print(f"Oldest Pending: {value:.1f} minutes ago")
            print()
        else:
            print(f"Error: {queue_status['error']}")
            print()
        
        # Top performers
        print("🏆 TOP PERFORMERS")
        performers = self.get_top_performers(3)
        if "error" not in performers:
            print("Top Creators:")
            for creator in performers['top_creators']:
                username = creator['username'] or 'Anonymous'
                print(f"  @{username}: {creator['total_received']:.2f} HTR")
            
            print("Top Supporters:")
            for supporter in performers['top_supporters']:
                username = supporter['username'] or 'Anonymous'
                print(f"  @{username}: {supporter['total_tipped']:.2f} HTR")
        else:
            print(f"Error: {performers['error']}")
        
        print("="*60)


async def main():
    """Main monitoring function."""
    monitor = TapToTipMonitor()
    monitor.print_metrics_report()


if __name__ == "__main__":
    asyncio.run(main())
