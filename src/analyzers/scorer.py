"""
Pump Score Calculator - Calculate RAVE-like pump scores for tokens
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class ScoreWeights:
    """Weights for different scoring factors"""
    supply_weight: float = 20.0      # Circulating supply factor
    exchange_flow_weight: float = 25.0  # Exchange flow pattern
    short_squeeze_weight: float = 25.0  # Short squeeze indicators
    catalyst_weight: float = 15.0    # News/catalyst factors
    momentum_weight: float = 15.0    # Price momentum


class PumpScorer:
    """
    Calculate pump score (0-100) for tokens based on RAVE-like characteristics:
    
    Score breakdown:
    - Supply factor (20%): Low circulating supply = high score
    - Exchange flow (25%): Pre-deposit, withdrawal patterns
    - Short squeeze (25%): Funding rate, liquidations, OI
    - Catalyst (15%): Exchange listings, events, partnerships
    - Momentum (15%): Price change velocity
    """
    
    def __init__(self, weights: ScoreWeights = None):
        self.weights = weights or ScoreWeights()
    
    def calculate_score(self, token: dict, extra_data: dict = None) -> dict:
        """
        Calculate comprehensive pump score
        
        Args:
            token: Token data from CoinGecko
            extra_data: Additional data (funding rate, whale flows, etc.)
        
        Returns:
            {
                "total_score": 85,
                "breakdown": {
                    "supply": {"score": 20, "max": 20, "details": "24.8% circ = +20"},
                    "exchange_flow": {"score": 0, "max": 25, "details": "No data"},
                    "squeeze": {"score": 0, "max": 25, "details": "No data"},
                    "catalyst": {"score": 10, "max": 15, "details": "Listed on Binance"},
                    "momentum": {"score": 15, "max": 15, "details": "5000%+ 7d"}
                },
                "alert_level": "HIGH"
            }
        """
        extra_data = extra_data or {}
        
        breakdown = {
            "supply": self._score_supply(token),
            "exchange_flow": self._score_exchange_flow(token, extra_data),
            "squeeze": self._score_short_squeeze(token, extra_data),
            "catalyst": self._score_catalyst(token, extra_data),
            "momentum": self._score_momentum(token)
        }
        
        # Calculate total
        total = sum(s["score"] for s in breakdown.values())
        max_possible = sum(s["max"] for s in breakdown.values())
        
        # Normalize to 100
        normalized = (total / max_possible * 100) if max_possible > 0 else 0
        
        # Determine alert level
        if normalized >= 85:
            alert_level = "🔴 EXTREME"
        elif normalized >= 75:
            alert_level = "🟠 HIGH"
        elif normalized >= 60:
            alert_level = "🟡 MEDIUM"
        else:
            alert_level = "🟢 LOW"
        
        return {
            "total_score": round(normalized, 1),
            "raw_score": round(total, 1),
            "max_score": round(max_possible, 1),
            "breakdown": breakdown,
            "alert_level": alert_level,
            "recommendation": self._get_recommendation(normalized)
        }
    
    def _score_supply(self, token: dict) -> dict:
        """Score based on circulating supply percentage"""
        circ_pct = token.get('circ_pct', 0) or 0
        max_score = self.weights.supply_weight
        
        if circ_pct < 20:
            score = max_score
            details = f"{circ_pct:.1f}% circ = MAX ({max_score})"
        elif circ_pct < 25:
            score = max_score * 0.9
            details = f"{circ_pct:.1f}% circ = +{score:.0f}"
        elif circ_pct < 30:
            score = max_score * 0.75
            details = f"{circ_pct:.1f}% circ = +{score:.0f}"
        elif circ_pct < 40:
            score = max_score * 0.5
            details = f"{circ_pct:.1f}% circ = +{score:.0f}"
        else:
            score = max_score * 0.2
            details = f"{circ_pct:.1f}% circ = +{score:.0f} (high float)"
        
        return {"score": score, "max": max_score, "details": details}
    
    def _score_exchange_flow(self, token: dict, extra_data: dict) -> dict:
        """
        Score exchange flow patterns
        Note: Requires on-chain data (not in basic token data)
        """
        max_score = self.weights.exchange_flow_weight
        
        # Check if we have exchange flow data
        deposit_detected = extra_data.get("exchange_deposit_detected", False)
        withdrawal_after = extra_data.get("exchange_withdrawal_after_deposit", False)
        flow_direction = extra_data.get("net_exchange_flow", "unknown")
        
        score = 0
        details = []
        
        if deposit_detected:
            score += max_score * 0.6
            details.append("Pre-squeeze deposit detected")
        
        if withdrawal_after:
            score += max_score * 0.4
            details.append("Withdrawal after deposit (squeeze pattern)")
        
        if flow_direction == "inflow":
            score += max_score * 0.2
            details.append("Net inflow to exchanges")
        elif flow_direction == "outflow":
            score += max_score * 0.1
            details.append("Net outflow from exchanges")
        
        if not details:
            details = ["No exchange flow data available"]
        
        return {
            "score": score,
            "max": max_score,
            "details": "; ".join(details)
        }
    
    def _score_short_squeeze(self, token: dict, extra_data: dict) -> dict:
        """Score short squeeze indicators"""
        max_score = self.weights.short_squeeze_weight
        
        funding_rate = extra_data.get("funding_rate", 0)  # % per 8h
        short_liquidation_24h = extra_data.get("short_liquidation_24h", 0)  # $
        oi_increase_24h = extra_data.get("oi_increase_24h", 0)  # %
        
        score = 0
        details = []
        
        # Funding rate scoring
        if funding_rate > 0.5:
            score += max_score * 0.6
            details.append(f"Funding rate {funding_rate:.2f}% = DANGER")
        elif funding_rate > 0.3:
            score += max_score * 0.4
            details.append(f"Funding rate {funding_rate:.2f}% = WARNING")
        elif funding_rate > 0.1:
            score += max_score * 0.2
            details.append(f"Funding rate {funding_rate:.2f}% = elevated")
        
        # Short liquidation scoring
        if short_liquidation_24h > 20_000_000:
            score += max_score * 0.4
            details.append(f"${short_liquidation_24h/1e6:.1f}M shorts liq = CASCADE")
        elif short_liquidation_24h > 10_000_000:
            score += max_score * 0.25
            details.append(f"${short_liquidation_24h/1e6:.1f}M shorts liq")
        elif short_liquidation_24h > 5_000_000:
            score += max_score * 0.15
            details.append(f"${short_liquidation_24h/1e6:.1f}M shorts liq")
        
        # OI increase scoring
        if oi_increase_24h > 100:
            score += max_score * 0.2
            details.append(f"OI +{oi_increase_24h:.0f}% = squeeze building")
        elif oi_increase_24h > 50:
            score += max_score * 0.1
            details.append(f"OI +{oi_increase_24h:.0f}%")
        
        if not details:
            details = ["No squeeze indicators available"]
        
        return {
            "score": score,
            "max": max_score,
            "details": "; ".join(details)
        }
    
    def _score_catalyst(self, token: dict, extra_data: dict) -> dict:
        """Score catalysts (listings, events, partnerships)"""
        max_score = self.weights.catalyst_weight
        
        has_binance = extra_data.get("listed_binance", False)
        has_coinbase = extra_data.get("listed_coinbase", False)
        has_okx = extra_data.get("listed_okx", False)
        has_upcoming_event = extra_data.get("upcoming_event", False)
        partnership_announced = extra_data.get("partnership", False)
        
        score = 0
        details = []
        
        # Exchange listings
        if has_binance:
            score += max_score * 0.4
            details.append("Binance listing")
        if has_coinbase:
            score += max_score * 0.3
            details.append("Coinbase listing")
        if has_okx:
            score += max_score * 0.2
            details.append("OKX listing")
        
        # Events
        if has_upcoming_event:
            score += max_score * 0.3
            details.append("Upcoming event")
        
        # Partnerships
        if partnership_announced:
            score += max_score * 0.2
            details.append("Partnership announced")
        
        if not details:
            details = ["No major catalyst detected"]
        
        return {
            "score": score,
            "max": max_score,
            "details": "; ".join(details)
        }
    
    def _score_momentum(self, token: dict) -> dict:
        """Score price momentum"""
        max_score = self.weights.momentum_weight
        
        change_7d = token.get('price_change_7d', 0) or 0
        change_24h = token.get('price_change_24h', 0) or 0
        vol_mcap_ratio = token.get('vol_mcap_ratio', 0) or 0
        
        score = 0
        details = []
        
        # 7d momentum
        if change_7d > 3000:
            score += max_score * 0.6
            details.append(f"{change_7d:.0f}% 7d = EXTREME")
        elif change_7d > 1000:
            score += max_score * 0.45
            details.append(f"{change_7d:.0f}% 7d = MAJOR")
        elif change_7d > 500:
            score += max_score * 0.35
            details.append(f"{change_7d:.0f}% 7d = BIG")
        elif change_7d > 200:
            score += max_score * 0.25
            details.append(f"{change_7d:.0f}% 7d")
        
        # 24h momentum
        if change_24h > 100:
            score += max_score * 0.3
            details.append(f"{change_24h:.0f}% 24h")
        elif change_24h > 50:
            score += max_score * 0.2
            details.append(f"{change_24h:.0f}% 24h")
        elif change_24h > 20:
            score += max_score * 0.1
            details.append(f"{change_24h:.0f}% 24h")
        
        # Volume/MCap ratio (high = potential squeeze)
        if vol_mcap_ratio > 20:
            score += max_score * 0.2
            details.append(f"Vol/MCap {vol_mcap_ratio:.0f}% = HIGH ACTIVITY")
        elif vol_mcap_ratio > 10:
            score += max_score * 0.1
            details.append(f"Vol/MCap {vol_mcap_ratio:.0f}%")
        
        if not details:
            details = ["Low momentum"]
        
        return {
            "score": score,
            "max": max_score,
            "details": "; ".join(details)
        }
    
    def _get_recommendation(self, score: float) -> str:
        """Get recommendation based on score"""
        if score >= 85:
            return "🔥 EXTREME PUMP CANDIDATE - Consider small position with tight stop"
        elif score >= 75:
            return "🟠 HIGH PUMP CANDIDATE - Monitor closely for entry"
        elif score >= 60:
            return "🟡 MEDIUM POTENTIAL - Wait for confirmation"
        else:
            return "🟢 LOW PRIORITY - No immediate action"


def test_scorer():
    """Test scorer with RAVE-like data"""
    scorer = PumpScorer()
    
    # Simulate RAVE data
    rave_token = {
        "id": "ravedao",
        "symbol": "RAVE",
        "current_price": 15.57,
        "price_change_7d": 5823,
        "price_change_24h": 17,
        "volume_24h": 622_000_000,
        "market_cap": 3_820_000_000,
        "circ_pct": 24.8,
        "vol_mcap_ratio": 16.3,
        "ath": 16.78
    }
    
    # Simulate extra data (funding, whale flows, etc.)
    rave_extra = {
        "listed_binance": True,
        "listed_coinbase": True,
        "exchange_deposit_detected": True,
        "exchange_withdrawal_after_deposit": True,
        "funding_rate": 0.45,  # High
        "short_liquidation_24h": 37_000_000,
        "upcoming_event": True
    }
    
    print("=== Testing RAVE Score ===")
    result = scorer.calculate_score(rave_token, rave_extra)
    
    print(f"\nTotal Score: {result['total_score']:.1f}/100 ({result['alert_level']})")
    print(f"\nBreakdown:")
    for factor, data in result['breakdown'].items():
        print(f"  {factor:15}: {data['score']:5.1f}/{data['max']:5.1f} | {data['details']}")
    
    print(f"\nRecommendation: {result['recommendation']}")
    
    # Test another token
    print("\n" + "="*50)
    print("=== Testing Normal Token ===")
    
    normal_token = {
        "id": "ethereum",
        "symbol": "ETH",
        "current_price": 2322,
        "price_change_7d": 10.5,
        "price_change_24h": 4.2,
        "volume_24h": 29_577_000_000,
        "market_cap": 280_000_000_000,
        "circ_pct": 100,
        "vol_mcap_ratio": 10.5
    }
    
    result2 = scorer.calculate_score(normal_token)
    print(f"\nTotal Score: {result2['total_score']:.1f}/100 ({result2['alert_level']})")
    print(f"\nBreakdown:")
    for factor, data in result2['breakdown'].items():
        print(f"  {factor:15}: {data['score']:5.1f}/{data['max']:5.1f} | {data['details']}")
    
    return True


if __name__ == "__main__":
    test_scorer()