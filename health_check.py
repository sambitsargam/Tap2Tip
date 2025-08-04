#!/usr/bin/env python3
"""
Health check script for Tap2Tip application.

This script can be used for monitoring and health checks in production.
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
from typing import Dict, Any

import requests
from sqlalchemy import create_engine, text
from decimal import Decimal

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HealthChecker:
    """Health checker for Tap2Tip application components."""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.hathor_node_url = os.getenv('HATHOR_NODE_URL', 'https://node1.testnet.hathor.network/v1a/')
        self.telegram_token = os.getenv('TELEGRAM_TOKEN')
    
    def check_database(self) -> Dict[str, Any]:
        """Check database connectivity and basic operations."""
        try:
            if not self.database_url:
                return {"status": "error", "message": "DATABASE_URL not configured"}
            
            engine = create_engine(self.database_url)
            with engine.connect() as conn:
                # Test basic query
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
                
                # Check if tables exist
                tables = ['creators', 'supporters', 'tip_queue', 'tip_records']
                for table in tables:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.fetchone()[0]
                    logger.info(f"Table {table}: {count} records")
            
            return {"status": "healthy", "message": "Database connection successful"}
        
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {"status": "error", "message": str(e)}
    
    def check_hathor_node(self) -> Dict[str, Any]:
        """Check Hathor node connectivity."""
        try:
            if not self.hathor_node_url:
                return {"status": "error", "message": "HATHOR_NODE_URL not configured"}
            
            # Test node status endpoint
            response = requests.get(f"{self.hathor_node_url.rstrip('/')}/health", timeout=10)
            response.raise_for_status()
            
            # Test network info
            response = requests.get(f"{self.hathor_node_url.rstrip('/')}/version", timeout=10)
            response.raise_for_status()
            version_info = response.json()
            
            return {
                "status": "healthy", 
                "message": "Hathor node accessible",
                "version": version_info.get("version", "unknown")
            }
        
        except Exception as e:
            logger.error(f"Hathor node health check failed: {e}")
            return {"status": "error", "message": str(e)}
    
    def check_telegram_bot(self) -> Dict[str, Any]:
        """Check Telegram bot connectivity."""
        try:
            if not self.telegram_token:
                return {"status": "error", "message": "TELEGRAM_TOKEN not configured"}
            
            # Test getMe endpoint
            response = requests.get(
                f"https://api.telegram.org/bot{self.telegram_token}/getMe",
                timeout=10
            )
            response.raise_for_status()
            bot_info = response.json()
            
            if not bot_info.get("ok"):
                return {"status": "error", "message": "Telegram API returned error"}
            
            return {
                "status": "healthy",
                "message": "Telegram bot accessible",
                "bot_username": bot_info["result"].get("username", "unknown")
            }
        
        except Exception as e:
            logger.error(f"Telegram bot health check failed: {e}")
            return {"status": "error", "message": str(e)}
    
    def check_environment(self) -> Dict[str, Any]:
        """Check environment configuration."""
        required_vars = [
            'TELEGRAM_TOKEN',
            'DATABASE_URL',
            'HATHOR_NETWORK',
            'HATHOR_NODE_URL'
        ]
        
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            return {
                "status": "warning",
                "message": f"Missing environment variables: {missing_vars}"
            }
        
        return {"status": "healthy", "message": "Environment configuration complete"}
    
    async def run_health_checks(self) -> Dict[str, Any]:
        """Run all health checks."""
        logger.info("Starting health checks...")
        
        checks = {
            "timestamp": datetime.utcnow().isoformat(),
            "environment": self.check_environment(),
            "database": self.check_database(),
            "hathor_node": self.check_hathor_node(),
            "telegram_bot": self.check_telegram_bot()
        }
        
        # Determine overall status
        statuses = [check["status"] for check in checks.values() if isinstance(check, dict) and "status" in check]
        
        if "error" in statuses:
            overall_status = "unhealthy"
        elif "warning" in statuses:
            overall_status = "degraded"
        else:
            overall_status = "healthy"
        
        checks["overall_status"] = overall_status
        
        logger.info(f"Health check completed. Status: {overall_status}")
        return checks


async def main():
    """Main health check function."""
    checker = HealthChecker()
    results = await checker.run_health_checks()
    
    # Print results
    print("\n" + "="*50)
    print("TAP2TIP HEALTH CHECK REPORT")
    print("="*50)
    print(f"Timestamp: {results['timestamp']}")
    print(f"Overall Status: {results['overall_status'].upper()}")
    print("-"*50)
    
    for component, result in results.items():
        if component in ['timestamp', 'overall_status']:
            continue
        
        if isinstance(result, dict):
            status = result.get('status', 'unknown')
            message = result.get('message', 'No message')
            
            status_emoji = {
                'healthy': '✅',
                'warning': '⚠️',
                'error': '❌',
                'unknown': '❓'
            }.get(status, '❓')
            
            print(f"{status_emoji} {component.title()}: {status}")
            print(f"   Message: {message}")
            
            # Additional info
            for key, value in result.items():
                if key not in ['status', 'message']:
                    print(f"   {key}: {value}")
            print()
    
    print("="*50)
    
    # Exit with appropriate code
    if results['overall_status'] == 'unhealthy':
        sys.exit(1)
    elif results['overall_status'] == 'degraded':
        sys.exit(2)
    else:
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
