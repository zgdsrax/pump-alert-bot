"""
Pump Alert Bot - Main Scheduler
Monitor tokens and send alerts when pump candidates detected
"""

import time
import schedule
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import yaml
from loguru import logger

# Add project root to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_collectors.coingecko import CoinGeckoCollector
from src.data_collectors.dexscreener import DEXScraperCollector
from src.analyzers.screener import TokenScreener, ScreenerConfig
from src.analyzers.scorer import PumpScorer, ScoreWeights
from src.alert_manager.telegram import TelegramAlertManager, DiscordAlertManager


class PumpAlertBot:
    """
    Main bot for monitoring and alerting on pump candidates
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialize bot with configuration
        
        Args:
            config_path: Path to config/settings.yaml
        """
        # Setup logging
        logger.add(
            "logs/bot_{time}.log",
            rotation="100 MB",
            retention="7 days",
            level="INFO",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
        )
        
        # Load config
        self.config = self._load_config(config_path)
        
        # Initialize components
        self.coingecko = CoinGeckoCollector()
        self.dex_screener = DEXScraperCollector()
        self.token_screener = TokenScreener()
        self.pump_scorer = PumpScorer()
        
        # Initialize alert managers
        self.telegram = TelegramAlertManager()
        self.discord = DiscordAlertManager()
        
        # Load alert channels config
        self._load_alert_config()
        
        # State
        self.last_check = None
        self.alerts_sent = []
        
        logger.info("Pump Alert Bot initialized")
    
    def _load_config(self, config_path: str = None) -> dict:
        """Load configuration from YAML"""
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
        
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded config from {config_path}")
            return config
        except Exception as e:
            logger.warning(f"Could not load config: {e}, using defaults")
            return {}
    
    def _load_alert_config(self):
        """Load alert channels configuration"""
        alert_config_path = Path(__file__).parent.parent / "config" / "alert_channels.yaml"
        
        try:
            with open(alert_config_path, 'r') as f:
                alert_config = yaml.safe_load(f)
            
            if 'telegram' in alert_config:
                tg = alert_config['telegram']
                self.telegram.configure(
                    bot_token=tg.get('bot_token', ''),
                    chat_id=tg.get('chat_id', '')
                )
                logger.info("Telegram configured")
            
            if 'discord' in alert_config:
                self.discord.configure(alert_config['discord'].get('webhook_url', ''))
                logger.info("Discord configured")
                
        except Exception as e:
            logger.warning(f"Could not load alert config: {e}")
    
    def scan_and_alert(self) -> Dict:
        """
        Main scan function - check tokens and send alerts if needed
        
        Returns:
            Summary dict of scan results
        """
        logger.info("Starting pump scan...")
        start_time = time.time()
        
        result = {
            "timestamp": datetime.now().isoformat(),
            "tokens_scanned": 0,
            "candidates_found": 0,
            "alerts_sent": 0,
            "errors": []
        }
        
        try:
            # 1. Fetch top tokens by volume
            logger.info("Fetching top tokens...")
            tokens = self.coingecko.get_top_coins(limit=100)
            result["tokens_scanned"] = len(tokens)
            
            if not tokens:
                logger.warning("No tokens fetched from CoinGecko")
                result["errors"].append("No data from CoinGecko")
                return result
            
            # 2. Calculate pump metrics for each token
            for token in tokens:
                token = self.coingecko.calculate_pump_metrics(token)
            
            # 3. Screen for candidates
            logger.info("Screening tokens for pump candidates...")
            candidates = self.token_screener.screen_tokens(tokens)
            result["candidates_found"] = len(candidates)
            
            logger.info(f"Found {len(candidates)} pump candidates")
            
            # 4. Score and alert on top candidates
            alert_threshold = self.config.get('scoring', {}).get('alert_threshold', 75)
            
            for candidate in candidates[:10]:  # Top 10
                try:
                    score_result = self.pump_scorer.calculate_score(candidate)
                    candidate["pump_score"] = score_result["total_score"]
                    candidate["alert_level"] = score_result["alert_level"]
                    
                    # Send alert if score exceeds threshold
                    if score_result["total_score"] >= alert_threshold:
                        logger.info(f"ALERT: {candidate['symbol']} - Score {score_result['total_score']}")
                        
                        if self.send_alerts(candidate, score_result):
                            result["alerts_sent"] += 1
                            
                except Exception as e:
                    logger.error(f"Error scoring {candidate.get('symbol', 'UNKNOWN')}: {e}")
                    result["errors"].append(str(e))
            
            # 5. Log summary
            elapsed = time.time() - start_time
            logger.info(f"Scan complete in {elapsed:.1f}s - Found {len(candidates)} candidates, sent {result['alerts_sent']} alerts")
            
            self.last_check = datetime.now()
            
        except Exception as e:
            logger.error(f"Scan error: {e}")
            result["errors"].append(str(e))
        
        return result
    
    def send_alerts(self, token: dict, score_result: dict) -> bool:
        """Send alerts to configured channels"""
        sent = False
        
        # Try Telegram
        if self.telegram.bot_token and self.telegram.chat_id:
            if self.telegram.send_alert(token, score_result):
                logger.info(f"Telegram alert sent for {token['symbol']}")
                sent = True
        
        # Try Discord
        if self.discord.webhook_url:
            if self.discord.send_alert(token, score_result):
                logger.info(f"Discord alert sent for {token['symbol']}")
                sent = True
        
        if not sent:
            # Log to console if no channels configured
            logger.info(f"ALERT (no channel): {token['symbol']} - Score {score_result['total_score']}/100")
            logger.info(f"  Price: ${token.get('current_price', 0):.6f}")
            logger.info(f"  7d Change: {token.get('price_change_7d', 0):.1f}%")
            logger.info(f"  Circ: {token.get('circ_pct', 0):.1f}%")
            logger.info(f"  Recommendation: {score_result.get('recommendation', '')}")
        
        return sent
    
    def run_once(self):
        """Run scan once (for testing)"""
        logger.info("=" * 50)
        logger.info("Running single pump scan...")
        result = self.scan_and_alert()
        
        print("\n" + "=" * 50)
        print("SCAN RESULTS")
        print("=" * 50)
        print(f"Time: {result['timestamp']}")
        print(f"Tokens scanned: {result['tokens_scanned']}")
        print(f"Candidates found: {result['candidates_found']}")
        print(f"Alerts sent: {result['alerts_sent']}")
        
        if result['errors']:
            print(f"Errors: {result['errors']}")
        
        return result
    
    def start_scheduler(self, interval_minutes: int = 15):
        """Start scheduled scanning"""
        interval = self.config.get('monitor', {}).get('check_interval_minutes', interval_minutes)
        
        logger.info(f"Starting scheduler - scan every {interval} minutes")
        print(f"\n🚀 Bot running - checking every {interval} minutes")
        print("Press Ctrl+C to stop\n")
        
        # Run immediately once
        self.run_once()
        
        # Schedule regular runs
        schedule.every(interval).minutes.do(self.scan_and_alert)
        
        # Keep running
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute for scheduled tasks


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pump Alert Bot")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to config/settings.yaml"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run scan once and exit"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=15,
        help="Scan interval in minutes (default: 15)"
    )
    
    args = parser.parse_args()
    
    # Initialize bot
    bot = PumpAlertBot(config_path=args.config)
    
    if args.once:
        # Run once and exit
        bot.run_once()
    else:
        # Start scheduler
        bot.start_scheduler(interval_minutes=args.interval)


if __name__ == "__main__":
    main()