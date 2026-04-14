# Pump Alert Bot

Monitor và alert cho các token pump kiểu RAVE-like (short squeeze + low float + high momentum).

## 🎯 Mục tiêu

Phát hiện sớm các tokens có potential pump dựa trên:
- Low circulating supply (< 30%)
- Price momentum breakout (> 200% 7d)
- Exchange flow patterns (whale behavior)
- Short squeeze indicators (funding rate, liquidation data)
- Social velocity growth

## 📁 Cấu trúc Project

```
pump-alert-bot/
├── config/
│   ├── settings.yaml          # API keys, thresholds
│   ├── tokens.yaml            # Watchlist tokens
│   └── alert_channels.yaml    # Telegram/Discord webhooks
├── src/
│   ├── data_collectors/
│   │   ├── coingecko.py       # Price, market data
│   │   ├── dexscreener.py     # DEX pairs, liquidity
│   │   └── onchain.py         # Whale tracking
│   ├── analyzers/
│   │   ├── screener.py        # Filter tokens meeting criteria
│   │   └── scorer.py          # Calculate pump score
│   ├── alert_manager/
│   │   ├── telegram.py
│   │   └── discord.py
│   └── bot.py                 # Main scheduler
├── tests/
│   ├── test_screener.py
│   └── test_scorer.py
├── data/                      # Cache data
├── logs/                      # Bot logs
├── requirements.txt
├── README.md
└── main.py
```

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run bot
python main.py

# Run with config
python main.py --config config/settings.yaml
```

## 📊 Scoring System

Token được score từ 0-100 dựa trên:

| Factor | Weight | Criteria |
|--------|--------|----------|
| Circulating Supply | 20% | < 25% = +20, < 30% = +15 |
| Exchange Flow | 25% | Pre-deposit +15, withdrawal post = +10 |
| Short Squeeze | 25% | Funding > 0.5% = +15, > 0.3% = +10 |
| Catalyst | 15% | New listing = +10, event = +5 |
| Momentum | 15% | 24h > 100% = +10, > 50% = +5 |

**Alert trigger:** Score >= 75

## 🔑 APIs Used (Free Tier)

- CoinGecko API (10-30 calls/min)
- DEX Screener (unlimited)
- DeBank API (free wallet data)

## ⚠️ Disclaimer

Đây là research tool, không phải financial advice. Trade có risk.