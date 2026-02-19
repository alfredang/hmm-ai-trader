# HMM AI Trader

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)
![Flask](https://img.shields.io/badge/Flask-API-000000?style=flat-square&logo=flask&logoColor=white)
![HMM](https://img.shields.io/badge/HMM-7_States-a855f7?style=flat-square)

**Hidden Markov Model-powered Bitcoin regime detection & algorithmic trading system** with real-time signal generation, multi-confirmation strategy, and interactive dark-themed dashboard.

---

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│   yfinance   │────▶│  data_loader  │────▶│   backtester.py  │
│  (BTC data)  │     │  (features)   │     │  (HMM + trades)  │
└──────────────┘     └──────────────┘     └────────┬─────────┘
                                                    │
                                          ┌─────────▼─────────┐
                                          │   api_server.py   │
                                          │   Flask :5000     │
                                          └─────────┬─────────┘
                                                    │ JSON
                                          ┌─────────▼─────────┐
                                          │  React Dashboard  │
                                          │  Vite :3000       │
                                          └───────────────────┘
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| ML Engine | `hmmlearn` — 7-state Gaussian HMM |
| Data | `yfinance` — hourly BTC-USD OHLCV |
| Indicators | `ta`, custom RSI/MACD/ADX/ATR |
| API | Flask + Flask-CORS |
| Frontend | React 18 + Vite + Recharts |
| Styling | Custom dark theme, JetBrains Mono |

## Project Structure

```
hmm-ai-trader/
├── data_loader.py      # Data fetching & feature engineering
├── backtester.py       # HMM training, regime detection, backtesting
├── api_server.py       # Flask REST API
├── requirements.txt    # Python dependencies
├── start.sh            # Launch script (API + frontend)
├── frontend/
│   ├── src/
│   │   ├── App.jsx     # Dashboard (signals, charts, trades)
│   │   ├── main.jsx    # Entry point
│   │   └── index.css   # Dark theme styles
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── README.md
```

## Getting Started

```bash
# Clone
git clone https://github.com/alfredang/hmm-ai-trader.git
cd hmm-ai-trader

# Install Python deps
pip install -r requirements.txt

# Install frontend deps
cd frontend && npm install && cd ..

# Run both servers
chmod +x start.sh && ./start.sh
```

Open **http://localhost:3000**, configure parameters, click **Run Analysis**.

## Strategy

### 7 Market Regimes

| Regime | Description | Color |
|--------|-------------|-------|
| 🟢 Bull Run | Strong uptrend, highest returns | `#00e676` |
| 🔵 Accumulation | Quiet accumulation, low volatility | `#29b6f6` |
| 🟡 Distribution | Smart money selling | `#ffa726` |
| 🟩 High Vol Bull | Volatile but bullish | `#76ff03` |
| 🟥 High Vol Bear | Volatile and bearish | `#ff5252` |
| ⬜ Noise/Chop | Sideways, no clear trend | `#78909c` |
| 🔴 Crash | Sharp decline, worst returns | `#d50000` |

### Entry Conditions (7/8 required)

1. RSI < 90 (not overbought extreme)
2. Price > SMA20 (positive momentum)
3. ATR < 2× average (volatility not extreme)
4. Volume > 20-period average
5. ADX > 20 (trending market)
6. Price > SMA50 (above long-term trend)
7. MACD > Signal line
8. Regime confidence > 60%

### Risk Management

- **Default:** 2.5× leverage, 7/8 confirmations, 48h cooldown
- **Aggressive:** 4× leverage, 5/8 confirmations, trailing stop
- **Exit:** Immediate on regime flip to bearish/crash

## Screenshots

> *Dashboard screenshots coming soon*

---

Built with 🧠 Hidden Markov Models and ☕ caffeine.
