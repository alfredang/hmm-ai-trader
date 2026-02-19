"""
backtester.py — HMM regime detection, strategy logic, and backtesting engine.
"""

import warnings
import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from data_loader import load_data

warnings.filterwarnings("ignore")

# Regime labels
REGIME_LABELS = [
    "bull_run", "accumulation", "distribution",
    "high_vol_bull", "high_vol_bear", "noise_chop", "crash"
]

REGIME_COLORS = {
    "bull_run": "#00e676",
    "accumulation": "#29b6f6",
    "distribution": "#ffa726",
    "high_vol_bull": "#76ff03",
    "high_vol_bear": "#ff5252",
    "noise_chop": "#78909c",
    "crash": "#d50000",
}


class HMMRegimeDetector:
    """Gaussian HMM with 7 states for market regime detection."""

    def __init__(self, n_states: int = 7, n_iter: int = 200):
        self.n_states = n_states
        self.model = GaussianHMM(
            n_components=n_states,
            covariance_type="full",
            n_iter=n_iter,
            random_state=42,
            verbose=False,
        )
        self.label_map = {}
        self.fitted = False

    def fit(self, df: pd.DataFrame):
        features = df[["returns", "range", "volume_change"]].values
        self.model.fit(features)
        self.fitted = True
        self._auto_label(df, features)
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        features = df[["returns", "range", "volume_change"]].values
        states = self.model.predict(features)
        return np.array([self.label_map.get(s, "noise_chop") for s in states])

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        features = df[["returns", "range", "volume_change"]].values
        return self.model.predict_proba(features)

    def _auto_label(self, df: pd.DataFrame, features: np.ndarray):
        states = self.model.predict(features)
        means = {}
        for s in range(self.n_states):
            mask = states == s
            if mask.sum() > 0:
                means[s] = {
                    "return": df["returns"].values[mask].mean(),
                    "range": df["range"].values[mask].mean(),
                    "vol_change": df["volume_change"].values[mask].mean(),
                    "count": int(mask.sum()),
                }
            else:
                means[s] = {"return": 0, "range": 0, "vol_change": 0, "count": 0}

        sorted_by_return = sorted(means.keys(), key=lambda x: means[x]["return"])
        # crash = lowest return, bull_run = highest return
        crash_state = sorted_by_return[0]
        bull_state = sorted_by_return[-1]

        remaining = [s for s in sorted_by_return[1:-1]]
        # Sort remaining by range (volatility)
        remaining_sorted = sorted(remaining, key=lambda x: means[x]["range"])

        labels = ["accumulation", "noise_chop", "distribution", "high_vol_bear", "high_vol_bull"]
        self.label_map = {crash_state: "crash", bull_state: "bull_run"}
        for i, state in enumerate(remaining_sorted):
            self.label_map[state] = labels[i] if i < len(labels) else "noise_chop"


def check_confirmations(row: pd.Series, regime: str, confidence: float, aggressive: bool = False) -> dict:
    """Check 8 confirmation signals. Returns dict of {name: bool}."""
    confirmations = {
        "RSI < 90": bool(row.get("RSI", 100) < 90),
        "Positive momentum": bool(row.get("Close", 0) > row.get("SMA20", float("inf"))),
        "Volatility OK": bool(row.get("ATR", 0) < 2 * row.get("ATR_avg", 0)) if row.get("ATR_avg", 0) > 0 else False,
        "Volume above avg": bool(row.get("Volume", 0) > row.get("vol_avg", float("inf"))),
        "ADX trending": bool(row.get("ADX", 0) > 20),
        "Above SMA50": bool(row.get("Close", 0) > row.get("SMA50", float("inf"))),
        "MACD positive": bool(row.get("MACD", 0) > row.get("MACD_signal", 0)),
        "Regime confidence": bool(confidence > 0.6),
    }
    return confirmations


def is_bullish(regime: str) -> bool:
    return regime in ("bull_run", "high_vol_bull", "accumulation")


def is_bearish(regime: str) -> bool:
    return regime in ("crash", "high_vol_bear", "distribution")


def backtest(
    df: pd.DataFrame,
    regimes: np.ndarray,
    proba: np.ndarray,
    leverage: float = 2.5,
    min_confirmations: int = 7,
    cooldown_hours: int = 48,
    aggressive: bool = False,
    initial_capital: float = 10000.0,
) -> dict:
    """
    Simulate trades over historical data.
    Returns dict with trades, equity_curve, metrics.
    """
    if aggressive:
        leverage = 4.0
        min_confirmations = 5

    equity = initial_capital
    peak_equity = initial_capital
    position = None  # None or {"entry_price", "entry_idx", "entry_date", "regime", "leverage"}
    trades = []
    equity_curve = []
    cooldown_until = None

    states_numeric = np.array([
        list(REGIME_LABELS).index(r) if r in REGIME_LABELS else 5
        for r in regimes
    ])

    for i in range(len(df)):
        row = df.iloc[i]
        regime = regimes[i]
        state_idx = states_numeric[i]
        confidence = float(proba[i][state_idx]) if state_idx < proba.shape[1] else 0.0
        price = float(row["Close"])
        dt = df.index[i]

        if position is not None:
            # Check exit
            if is_bearish(regime):
                pnl_pct = (price / position["entry_price"] - 1) * position["leverage"]
                pnl = equity * pnl_pct
                equity += pnl
                trades.append({
                    "entry_date": str(position["entry_date"]),
                    "exit_date": str(dt),
                    "entry_price": position["entry_price"],
                    "exit_price": price,
                    "regime": position["regime"],
                    "exit_regime": regime,
                    "leverage": position["leverage"],
                    "pnl_pct": round(pnl_pct * 100, 2),
                    "pnl": round(pnl, 2),
                    "equity_after": round(equity, 2),
                })
                position = None
                cooldown_until = i + cooldown_hours
        else:
            # Check entry
            if cooldown_until and i < cooldown_until:
                pass
            elif is_bullish(regime):
                confs = check_confirmations(row, regime, confidence, aggressive)
                passed = sum(confs.values())
                if passed >= min_confirmations:
                    position = {
                        "entry_price": price,
                        "entry_idx": i,
                        "entry_date": dt,
                        "regime": regime,
                        "leverage": leverage,
                        "confirmations": confs,
                    }

        # Track equity
        current_equity = equity
        if position is not None:
            unrealized = (price / position["entry_price"] - 1) * position["leverage"]
            current_equity = equity * (1 + unrealized)

        peak_equity = max(peak_equity, current_equity)
        equity_curve.append({
            "date": str(dt),
            "equity": round(current_equity, 2),
            "price": price,
            "regime": regime,
        })

    # Close any open position at end
    if position is not None:
        price = float(df.iloc[-1]["Close"])
        pnl_pct = (price / position["entry_price"] - 1) * position["leverage"]
        pnl = equity * pnl_pct
        equity += pnl
        trades.append({
            "entry_date": str(position["entry_date"]),
            "exit_date": str(df.index[-1]),
            "entry_price": position["entry_price"],
            "exit_price": price,
            "regime": position["regime"],
            "exit_regime": regimes[-1],
            "leverage": position["leverage"],
            "pnl_pct": round(pnl_pct * 100, 2),
            "pnl": round(pnl, 2),
            "equity_after": round(equity, 2),
        })

    # Metrics
    equity_series = pd.Series([e["equity"] for e in equity_curve])
    buy_hold_return = (float(df.iloc[-1]["Close"]) / float(df.iloc[0]["Close"]) - 1) * 100
    total_return = ((equity - initial_capital) / initial_capital) * 100

    returns_series = equity_series.pct_change().dropna()
    sharpe = (returns_series.mean() / returns_series.std() * np.sqrt(8760)) if returns_series.std() > 0 else 0

    drawdowns = (equity_series / equity_series.cummax() - 1)
    max_drawdown = float(drawdowns.min()) * 100

    winning = [t for t in trades if t["pnl"] > 0]
    win_rate = (len(winning) / len(trades) * 100) if trades else 0

    metrics = {
        "total_return": round(total_return, 2),
        "buy_hold_return": round(buy_hold_return, 2),
        "alpha": round(total_return - buy_hold_return, 2),
        "sharpe_ratio": round(float(sharpe), 2),
        "win_rate": round(win_rate, 1),
        "max_drawdown": round(max_drawdown, 2),
        "total_trades": len(trades),
        "initial_capital": initial_capital,
        "final_equity": round(equity, 2),
    }

    return {
        "trades": trades,
        "equity_curve": equity_curve,
        "metrics": metrics,
    }


def run_analysis(
    ticker: str = "BTC-USD",
    days: int = 730,
    interval: str = "1h",
    leverage: float = 2.5,
    min_confirmations: int = 7,
    cooldown_hours: int = 48,
    aggressive: bool = False,
) -> dict:
    """Full pipeline: load data → fit HMM → backtest → return results."""
    df = load_data(ticker, days, interval)

    detector = HMMRegimeDetector(n_states=7)
    detector.fit(df)

    regimes = detector.predict(df)
    proba = detector.predict_proba(df)

    results = backtest(
        df, regimes, proba,
        leverage=leverage,
        min_confirmations=min_confirmations,
        cooldown_hours=cooldown_hours,
        aggressive=aggressive,
    )

    # Current signal
    last_row = df.iloc[-1]
    last_regime = regimes[-1]
    last_state_idx = list(REGIME_LABELS).index(last_regime) if last_regime in REGIME_LABELS else 5
    last_confidence = float(proba[-1][last_state_idx]) if last_state_idx < proba.shape[1] else 0
    last_confs = check_confirmations(last_row, last_regime, last_confidence, aggressive)
    passed = sum(last_confs.values())

    if is_bullish(last_regime) and passed >= min_confirmations:
        signal = "LONG"
    elif is_bearish(last_regime):
        signal = "SHORT"
    else:
        signal = "CASH"

    results["current_signal"] = {
        "regime": last_regime,
        "confidence": round(last_confidence * 100, 1),
        "signal": signal,
        "confirmations": {k: bool(v) for k, v in last_confs.items()},
        "confirmations_passed": passed,
        "price": float(last_row["Close"]),
        "timestamp": str(df.index[-1]),
    }

    results["regime_colors"] = REGIME_COLORS

    # Downsample equity curve for frontend (max 2000 points)
    ec = results["equity_curve"]
    if len(ec) > 2000:
        step = len(ec) // 2000
        results["equity_curve"] = ec[::step]

    return results


if __name__ == "__main__":
    print("Running analysis with 60 days of hourly data...")
    results = run_analysis(days=60, interval="1h")
    m = results["metrics"]
    s = results["current_signal"]
    print(f"\nRegime: {s['regime']} | Signal: {s['signal']} | Confidence: {s['confidence']}%")
    print(f"Return: {m['total_return']}% | Alpha: {m['alpha']}% | Sharpe: {m['sharpe_ratio']}")
    print(f"Win Rate: {m['win_rate']}% | Max DD: {m['max_drawdown']}% | Trades: {m['total_trades']}")
