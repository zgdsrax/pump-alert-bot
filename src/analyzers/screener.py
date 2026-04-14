"""
Screener - Filter tokens meeting pump criteria
"""

from typing import List, Dict, Optional
from dataclasses import dataclass
import yaml


@dataclass
class ScreenerConfig:
    """Configuration for screening criteria"""
    min_price_change_7d: float = 200.0  # Minimum 7d change %
    min_volume_usd: float = 10_000_000   # Minimum volume in USD
    very_low_supply_threshold: float = 25.0  # Circulating supply < 25%
    low_supply_threshold: float = 30.0     # Circulating supply < 30%
    min_market_cap: float = 1_000_000     # Minimum market cap


class TokenScreener:
    """
    Screen tokens for pump candidates based on criteria:
    - Low circulating supply (thin float)
    - High price momentum
    - Sufficient volume/liquidity
    - Exchange presence
    """
    
    def __init__(self, config: ScreenerConfig = None):
        self.config = config or ScreenerConfig()
    
    def load_config_from_yaml(self, config_path: str):
        """Load configuration from YAML file"""
        with open(config_path, 'r') as f:
            config_dict = yaml.safe_load(f)
        
        # Parse settings
        if 'scoring' in config_dict:
            self.config.min_price_change_7d = config_dict['scoring'].get('min_price_change_7d', 200)
            self.config.min_volume_usd = config_dict['scoring'].get('min_volume_usd', 10_000_000)
        
        if 'supply' in config_dict:
            self.config.very_low_supply_threshold = config_dict['supply'].get('very_low_threshold', 25)
            self.config.low_supply_threshold = config_dict['supply'].get('low_threshold', 30)
        
        return self
    
    def screen_tokens(self, tokens: List[dict]) -> List[dict]:
        """
        Screen a list of tokens and return those meeting criteria
        
        Args:
            tokens: List of token data dicts from CoinGecko
        
        Returns:
            Filtered list of tokens meeting pump criteria
        """
        results = []
        
        for token in tokens:
            if self._is_pump_candidate(token):
                # Calculate additional metrics
                token['screening_flags'] = self._get_screening_flags(token)
                results.append(token)
        
        # Sort by 7d change descending
        results.sort(key=lambda x: x.get('price_change_7d', 0), reverse=True)
        
        return results
    
    def _is_pump_candidate(self, token: dict) -> bool:
        """Check if token meets basic pump candidate criteria"""
        
        # Check 7d price change
        change_7d = token.get('price_change_7d', 0) or 0
        if change_7d < self.config.min_price_change_7d:
            return False
        
        # Check volume
        volume = token.get('volume_24h', 0) or 0
        if volume < self.config.min_volume_usd:
            return False
        
        # Check market cap
        mcap = token.get('market_cap', 0) or 0
        if mcap < self.config.min_market_cap:
            return False
        
        # Check circulating supply %
        circ_pct = token.get('circ_pct', 0) or 0
        # Must have low float to be interesting pump candidate
        # Exception: very high volume tokens might still be interesting
        if circ_pct > 50 and change_7d < 500:
            return False
        
        return True
    
    def _get_screening_flags(self, token: dict) -> List[str]:
        """Get list of flags for why this token is a candidate"""
        flags = []
        
        circ_pct = token.get('circ_pct', 0) or 0
        if circ_pct < self.config.very_low_supply_threshold:
            flags.append("⚠️ VERY_LOW_FLOAT")
        elif circ_pct < self.config.low_supply_threshold:
            flags.append("🔴 LOW_FLOAT")
        
        change_7d = token.get('price_change_7d', 0) or 0
        if change_7d > 500:
            flags.append("🚀 EXTREME_PUMP")
        elif change_7d > 200:
            flags.append("📈 BIG_PUMP")
        
        vol_mcap = token.get('vol_mcap_ratio', 0) or 0
        if vol_mcap > 20:
            flags.append("💧 HIGH_VOLUME")
        elif vol_mcap > 10:
            flags.append("💧 VOLUME_SPIKE")
        
        volume = token.get('volume_24h', 0) or 0
        if volume > 100_000_000:
            flags.append("🔥 MEGA_VOLUME")
        
        # Check for ATH proximity
        ath = token.get('ath', 0) or 0
        current = token.get('current_price', 0) or 0
        if ath > 0 and current > 0:
            ath_distance = ((ath - current) / ath) * 100
            if ath_distance < 5:
                flags.append("🎯 NEAR_ATH")
        
        return flags
    
    def filter_low_float_tokens(self, tokens: List[dict], threshold: float = 30) -> List[dict]:
        """Filter tokens with circulating supply below threshold %"""
        return [t for t in tokens if (t.get('circ_pct', 0) or 0) < threshold]
    
    def filter_high_momentum(self, tokens: List[dict], threshold_7d: float = 200) -> List[dict]:
        """Filter tokens with 7d price change above threshold"""
        return [t for t in tokens if (t.get('price_change_7d', 0) or 0) > threshold_7d]
    
    def get_top_candidates(self, tokens: List[dict], limit: int = 10) -> List[dict]:
        """Get top N pump candidates sorted by 7d change"""
        screened = self.screen_tokens(tokens)
        return screened[:limit]


def test_screener():
    """Test screener with mock data"""
    screener = TokenScreener()
    
    # Mock data simulating CoinGecko response
    mock_tokens = [
        {
            "id": "ravedao",
            "symbol": "RAVE",
            "current_price": 15.57,
            "price_change_7d": 5823,
            "price_change_24h": 17,
            "volume_24h": 622_000_000,
            "market_cap": 3_820_000_000,
            "circulating_supply": 248_000_000,
            "total_supply": 1_000_000_000,
            "circ_pct": 24.8,
            "ath": 16.78
        },
        {
            "id": "bitcoin",
            "symbol": "BTC",
            "current_price": 74365,
            "price_change_7d": 8,
            "price_change_24h": 2.8,
            "volume_24h": 65_621_000_000,
            "market_cap": 1_460_000_000_000,
            "circulating_supply": 19_600_000,
            "total_supply": 21_000_000,
            "circ_pct": 93,
            "ath": 73000
        },
        {
            "id": "some-pump-token",
            "symbol": "PUMP",
            "current_price": 0.001,
            "price_change_7d": 1500,
            "price_change_24h": 200,
            "volume_24h": 50_000_000,
            "market_cap": 2_000_000,
            "circulating_supply": 1_000_000_000,
            "total_supply": 10_000_000_000,
            "circ_pct": 10,
            "ath": 0.005
        },
        {
            "id": "normal-token",
            "symbol": "NORM",
            "current_price": 1.50,
            "price_change_7d": 5,
            "price_change_24h": -2,
            "volume_24h": 5_000_000,
            "market_cap": 50_000_000,
            "circulating_supply": 30_000_000,
            "total_supply": 100_000_000,
            "circ_pct": 30,
            "ath": 2.00
        }
    ]
    
    print("=== Testing Screener ===")
    candidates = screener.screen_tokens(mock_tokens)
    
    print(f"Found {len(candidates)} candidates:")
    for t in candidates:
        print(f"\n  {t['symbol']}: {t['price_change_7d']:.0f}% 7d, {t['circ_pct']:.1f}% circ")
        print(f"    Flags: {t.get('screening_flags', [])}")
    
    print("\n=== Top 3 Candidates ===")
    top = screener.get_top_candidates(mock_tokens, limit=3)
    for i, t in enumerate(top):
        print(f"{i+1}. {t['symbol']} - {t['price_change_7d']:.0f}%")
    
    return len(candidates) > 0


if __name__ == "__main__":
    test_screener()