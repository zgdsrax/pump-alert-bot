"""
Telegram Alert Manager - Send pump alerts to Telegram
"""

import requests
from typing import Optional
from loguru import logger


class TelegramAlertManager:
    """Send alerts to Telegram channel/bot"""
    
    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token or ""
        self.chat_id = chat_id or ""
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
    
    def configure(self, bot_token: str, chat_id: str):
        """Configure with bot token and chat ID"""
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    def test_connection(self) -> bool:
        """Test Telegram connection"""
        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram not configured - skipping test")
            return False
        
        try:
            response = requests.get(
                self.api_url,
                params={
                    "chat_id": self.chat_id,
                    "text": "✅ Pump Alert Bot connected!"
                },
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Telegram test failed: {e}")
            return False
    
    def send_alert(self, token_data: dict, score_result: dict) -> bool:
        """
        Send pump alert to Telegram
        
        Args:
            token_data: Token information
            score_result: Score breakdown from PumpScorer
        
        Returns:
            True if sent successfully
        """
        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram not configured - cannot send alert")
            return False
        
        # Format message
        message = self._format_alert_message(token_data, score_result)
        
        try:
            response = requests.post(
                self.api_url,
                json={
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True
                },
                timeout=15
            )
            
            if response.status_code == 200:
                logger.info(f"Telegram alert sent for {token_data.get('symbol', 'UNKNOWN')}")
                return True
            else:
                logger.error(f"Telegram send failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Telegram error: {e}")
            return False
    
    def _format_alert_message(self, token: dict, score: dict) -> str:
        """Format alert message in HTML"""
        symbol = token.get('symbol', 'UNKNOWN')
        price = token.get('current_price', 0)
        change_7d = token.get('price_change_7d', 0)
        circ_pct = token.get('circ_pct', 0)
        volume = token.get('volume_24h', 0)
        mktcap = token.get('market_cap', 0)
        
        total_score = score.get('total_score', 0)
        alert_level = score.get('alert_level', 'UNKNOWN')
        recommendation = score.get('recommendation', '')
        
        message = f"""🔔 <b>PUMP ALERT</b> {alert_level}

📊 <b>{symbol}</b>
💰 Price: ${price:,.6f}
📈 7d Change: {change_7d:,.1f}%
🔄 Circ: {circ_pct:.1f}%
📊 Vol 24h: ${volume/1e6:.1f}M
🏦 MCap: ${mktcap/1e9:.2f}B

🎯 <b>Score: {total_score:.0f}/100</b>

📋 Breakdown:"""

        for factor, data in score.get('breakdown', {}).items():
            message += f"\n   • {factor}: {data['score']:.0f}/{data['max']:.0f} - {data['details']}"

        message += f"""

💡 {recommendation}

⏰ {requestsdatetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

        return message
    
    def send_simple_alert(self, symbol: str, message: str) -> bool:
        """Send simple text alert"""
        if not self.bot_token or not self.chat_id:
            return False
        
        try:
            response = requests.post(
                self.api_url,
                json={
                    "chat_id": self.chat_id,
                    "text": f"🔔 {symbol}: {message}"
                },
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Telegram simple alert failed: {e}")
            return False


class DiscordAlertManager:
    """Send alerts to Discord webhook"""
    
    def __init__(self, webhook_url: str = None):
        self.webhook_url = webhook_url or ""
    
    def configure(self, webhook_url: str):
        """Configure with Discord webhook URL"""
        self.webhook_url = webhook_url
    
    def send_alert(self, token_data: dict, score_result: dict) -> bool:
        """Send pump alert to Discord"""
        if not self.webhook_url:
            logger.warning("Discord not configured - cannot send alert")
            return False
        
        symbol = token_data.get('symbol', 'UNKNOWN')
        price = token_data.get('current_price', 0)
        change_7d = token_data.get('price_change_7d', 0)
        circ_pct = token_data.get('circ_pct', 0)
        volume = token_data.get('volume_24h', 0)
        mktcap = token_data.get('market_cap', 0)
        
        total_score = score_result.get('total_score', 0)
        alert_level = score_result.get('alert_level', 'UNKNOWN')
        
        # Determine color based on score
        if total_score >= 85:
            color = 0xFF0000  # Red
        elif total_score >= 75:
            color = 0xFF8800  # Orange
        elif total_score >= 60:
            color = 0xFFFF00  # Yellow
        else:
            color = 0x00FF00  # Green
        
        embed = {
            "title": f"🔔 PUMP ALERT - {symbol}",
            "description": score_result.get('recommendation', ''),
            "color": color,
            "fields": [
                {"name": "Price", "value": f"${price:,.6f}", "inline": True},
                {"name": "7d Change", "value": f"{change_7d:,.1f}%", "inline": True},
                {"name": "Score", "value": f"{total_score:.0f}/100", "inline": True},
                {"name": "Circulating", "value": f"{circ_pct:.1f}%", "inline": True},
                {"name": "Volume 24h", "value": f"${volume/1e6:.1f}M", "inline": True},
                {"name": "Market Cap", "value": f"${mktcap/1e9:.2f}B", "inline": True}
            ],
            "footer": {"text": f"{alert_level} | Pump Alert Bot"}
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json={"embeds": [embed]},
                timeout=10
            )
            return response.status_code in [200, 204]
        except Exception as e:
            logger.error(f"Discord error: {e}")
            return False


def test_alert_managers():
    """Test alert managers (requires config)"""
    print("=== Testing Alert Managers ===")
    print("Telegram: Not configured (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)")
    print("Discord: Not configured (set DISCORD_WEBHOOK_URL)")
    print("\nTo configure, add to config/alert_channels.yaml:")
    print("""
telegram:
  bot_token: "YOUR_BOT_TOKEN"
  chat_id: "YOUR_CHAT_ID"

discord:
  webhook_url: "https://discord.com/api/webhooks/..."
    """)
    return True


if __name__ == "__main__":
    test_alert_managers()