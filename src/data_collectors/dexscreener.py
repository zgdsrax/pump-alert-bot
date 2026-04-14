"""
Data collector for DEX Screener API
Handles DEX pairs, liquidity, and price data from decentralized exchanges
"""

import requests
from typing import Optional, Dict, List
from loguru import logger


class DEXScraperCollector:
    """Collect DEX data from DEX Screener API"""
    
    BASE_URL = "https://api.dexscreener.com"
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_token_pairs(self, token_address: str, chain: str = "ethereum") -> List[dict]:
        """
        Get all DEX pairs for a token address
        
        Args:
            token_address: Token contract address
            chain: blockchain (ethereum, solana, base, etc.)
        
        Returns: List of pairs with price, volume, liquidity
        """
        try:
            url = f"{self.BASE_URL}/latest/dex/tokens/{token_address}"
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            pairs = data.get("pairs", [])
            results = []
            
            for p in pairs:
                results.append({
                    "chain": p.get("chainId"),
                    "dex": p.get("dexId"),
                    "pair_address": p.get("pairAddress"),
                    "base_token": p.get("baseToken", {}).get("symbol"),
                    "quote_token": p.get("quoteToken", {}).get("symbol"),
                    "price_usd": float(p.get("priceUsd", 0)),
                    "price_native": float(p.get("priceNative", 0)),
                    "volume_24h": float(p.get("volume24h", 0)),
                    "liquidity": float(p.get("liquidity", 0)),
                    "market_cap": float(p.get("marketCap", 0)),
                    "price_change_1h": p.get("priceChange", {}).get("h1"),
                    "price_change_6h": p.get("priceChange", {}).get("h6"),
                    "price_change_24h": p.get("priceChange", {}).get("h24"),
                    "txns_24h": p.get("txns", {}).get("h24", {}),
                    "url": p.get("url"),
                    "created_at": p.get("pairCreatedAt")
                })
            
            return results
            
        except requests.RequestException as e:
            logger.error(f"DEX Screener API error: {e}")
            return []
    
    def get_pair_by_address(self, chain: str, pair_address: str) -> Optional[dict]:
        """Get specific pair data by chain and address"""
        try:
            url = f"{self.BASE_URL}/latest/dex/pairs/{chain}/{pair_address}"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 404:
                return None
            
            response.raise_for_status()
            data = response.json()
            
            return {
                "chain": data.get("chainId"),
                "dex": data.get("dexId"),
                "pair_address": data.get("pairAddress"),
                "price_usd": float(data.get("priceUsd", 0)),
                "volume_24h": float(data.get("volume24h", 0)),
                "liquidity": float(data.get("liquidity", 0)),
                "buy_volume_24h": float(data.get("buys24h", 0)),
                "sell_volume_24h": float(data.get("sells24h", 0))
            }
            
        except requests.RequestException as e:
            logger.error(f"DEX pair lookup error: {e}")
            return None
    
    def get_trending_pairs(self, chain: str = None, limit: int = 50) -> List[dict]:
        """
        Get trending pairs across DEXes
        
        Args:
            chain: filter by chain (optional)
            limit: number of pairs to return
        """
        try:
            url = f"{self.BASE_URL}/latest/dex/pairs"
            params = {"limit": limit}
            if chain:
                params["chain"] = chain
            
            response = self.session.get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            pairs = data.get("pairs", [])
            results = []
            
            for p in pairs[:limit]:
                results.append({
                    "chain": p.get("chainId"),
                    "dex": p.get("dexId"),
                    "pair_address": p.get("pairAddress"),
                    "base_token": p.get("baseToken", {}).get("symbol"),
                    "quote_token": p.get("quoteToken", {}).get("symbol"),
                    "price_usd": float(p.get("priceUsd", 0)),
                    "volume_24h": float(p.get("volume24h", 0)),
                    "liquidity": float(p.get("liquidity", 0)),
                    "price_change_1h": p.get("priceChange", {}).get("h1"),
                    "price_change_24h": p.get("priceChange", {}).get("h24"),
                })
            
            return results
            
        except requests.RequestException as e:
            logger.error(f"DEX trending error: {e}")
            return []


def test_dex_collector():
    """Test DEX collector"""
    collector = DEXScraperCollector()
    
    # Test trending
    print("=== Testing trending pairs ===")
    trending = collector.get_trending_pairs(limit=10)
    print(f"Got {len(trending)} trending pairs")
    
    if trending:
        for p in trending[:5]:
            print(f"  {p['chain']}/{p['dex']}: {p.get('base_token', '?')} = ${p['price_usd']:.6f}, vol: ${p['volume_24h']/1e6:.2f}M")
    
    return len(trending) > 0


if __name__ == "__main__":
    test_dex_collector()