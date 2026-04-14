"""
Data collector for CoinGecko API
Handles price, market cap, volume, and supply data
"""

import requests
import time
from typing import Optional, Dict, List
from loguru import logger


class CoinGeckoCollector:
    """Collect market data from CoinGecko API"""
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(self, rate_limit_delay: float = 1.5):
        self.rate_limit_delay = rate_limit_delay
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "PumpAlertBot/1.0"
        })
    
    def _get(self, endpoint: str, params: dict = None) -> Optional[dict]:
        """Make rate-limited GET request"""
        url = f"{self.BASE_URL}/{endpoint}"
        try:
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 429:
                logger.warning("CoinGecko rate limit hit, waiting...")
                time.sleep(self.rate_limit_delay * 3)
                return self._get(endpoint, params)
            
            response.raise_for_status()
            time.sleep(self.rate_limit_delay)  # Rate limit
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"CoinGecko API error: {e}")
            return None
    
    def get_coin_market_data(self, coin_id: str) -> Optional[dict]:
        """
        Get detailed market data for a single coin
        
        Returns: {
            id, symbol, name, current_price, market_cap,
            volume_24h, circulating_supply, total_supply,
            price_change_24h, price_change_7d, ath, ath_date
        }
        """
        data = self._get(f"coins/{coin_id}", {
            "localization": "false",
            "tickers": "false",
            "community_data": "false",
            "developer_data": "false"
        })
        
        if not data or "market_data" not in data:
            return None
        
        md = data["market_data"]
        return {
            "id": data["id"],
            "symbol": data["symbol"].upper(),
            "name": data["name"],
            "current_price": md["current_price"]["usd"],
            "market_cap": md["market_cap"]["usd"],
            "volume_24h": md["total_volume"]["usd"],
            "circulating_supply": md["circulating_supply"],
            "total_supply": md["total_supply"],
            "max_supply": md.get("max_supply"),
            "price_change_24h": md.get("price_change_percentage_24h", 0),
            "price_change_7d": md.get("price_change_percentage_7d", 0),
            "price_change_30d": md.get("price_change_percentage_30d", 0),
            "ath": md["ath"]["usd"],
            "ath_date": md["ath_date"]["usd"],
            "rank": md.get("market_cap_rank")
        }
    
    def get_top_coins(self, limit: int = 100, page: int = 1) -> List[dict]:
        """
        Get top coins by volume for scanning
        
        Returns list of {
            id, symbol, current_price, price_change_7d,
            volume_24h, market_cap, circulating_supply, total_supply
        }
        """
        data = self._get("coins/markets", {
            "vs_currency": "usd",
            "order": "volume_desc",
            "per_page": min(limit, 100),
            "page": page,
            "sparkline": "false",
            "price_change_percentage": "7d,24h"
        })
        
        if not data:
            return []
        
        result = []
        for c in data:
            circ = c.get("circulating_supply", 0)
            total = c.get("total_supply", 1) or 1
            result.append({
                "id": c["id"],
                "symbol": c["symbol"].upper(),
                "name": c["name"],
                "current_price": c["current_price"],
                "price_change_24h": c.get("price_change_percentage_24h", 0) or 0,
                "price_change_7d": c.get("price_change_percentage_7d_in_currency", 0) or 0,
                "volume_24h": c.get("total_volume", 0),
                "market_cap": c.get("market_cap", 0),
                "circulating_supply": circ,
                "total_supply": total,
                "circ_pct": (circ / total * 100) if total > 0 else 100
            })
        
        return result
    
    def get_coins_by_category(self, category: str, limit: int = 50) -> List[dict]:
        """Get coins by category (e.g., 'recently_added', 'gainers')"""
        # CoinGecko doesn't have direct category endpoint for this
        # Use top_coins and filter
        return self.get_top_coins(limit)
    
    def calculate_pump_metrics(self, coin_data: dict) -> dict:
        """
        Calculate key metrics for pump detection
        
        Adds:
        - circ_pct: circulating supply percentage
        - vol_mcap_ratio: volume/market cap ratio
        - pump_score_estimate: quick estimate for sorting
        """
        if "circulating_supply" not in coin_data or "total_supply" not in coin_data:
            return coin_data
        
        circ = coin_data.get("circulating_supply", 0)
        total = coin_data.get("total_supply", 1) or 1
        vol = coin_data.get("volume_24h", 0)
        mcap = coin_data.get("market_cap", 1) or 1
        
        coin_data["circ_pct"] = (circ / total * 100) if total > 0 else 100
        coin_data["vol_mcap_ratio"] = (vol / mcap * 100) if mcap > 0 else 0
        
        return coin_data


def test_collector():
    """Test CoinGecko collector"""
    collector = CoinGeckoCollector()
    
    # Test single coin
    print("=== Testing single coin (RAVE) ===")
    rave = collector.get_coin_market_data("ravedao")
    if rave:
        print(f"RAVE: ${rave['current_price']}")
        print(f"  7d: {rave['price_change_7d']:.1f}%")
        print(f"  Circ: {rave['circulating_supply']/1e6:.1f}M / {rave['total_supply']/1e6:.1f}M")
        print(f"  Circ %: {rave['circulating_supply']/rave['total_supply']*100:.1f}%")
    
    # Test top coins
    print("\n=== Testing top coins ===")
    top = collector.get_top_coins(20)
    print(f"Got {len(top)} coins")
    if top:
        print(f"First: {top[0]['symbol']} = ${top[0]['current_price']}")
    
    return rave is not None


if __name__ == "__main__":
    test_collector()