"""
data_loader.py — Fetch Bitcoin OHLCV data via yfinance with feature engineering.
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


def fetch_btc_data(ticker: str = "BTC-USD", days: int = 730, interval: str = "1h") -> pd.DataFrame:
    """
    Download BTC-USD data from yfinance.
    For hourly data, yfinance limits to ~730 days but only returns last 730 days max.
    We chunk requests to stay within yfinance's 60-day hourly window.
    """
    end = datetime.now()
    start = end - timedelta(days=days)

    if interval == "1h":
        # yfinance hourly data limited to 730 days, fetched in 59-day chunks
        chunks = []
        chunk_start = start
        while chunk_start < end:
            chunk_end = min(chunk_start + timedelta(days=59), end)
            try:
                df = yf.download(
                    ticker,
                    start=chunk_start.strftime("%Y-%m-%d"),
                    end=chunk_end.strftime("%Y-%m-%d"),
                    interval=interval,
                    progress=False,
                    auto_adjust=True,
                )
                if not df.empty:
                    chunks.append(df)
            except Exception as e:
                print(f"Warning: chunk {chunk_start} to {chunk_end} failed: {e}")
            chunk_start = chunk_end
        if not chunks:
            raise ValueError("No data fetched. Try a shorter period or daily interval.")
        data = pd.concat(chunks)
        data = data[~data.index.duplicated(keep="first")]
        data.sort_index(inplace=True)
    else:
        data = yf.download(
            ticker,
            start=start.strftime("%Y-%m-%d"),
            end=end.strftime("%Y-%m-%d"),
            interval=interval,
            progress=False,
            auto_adjust=True,
        )

    if data.empty:
        raise ValueError(f"No data returned for {ticker}")

    # Handle multi-index columns from yfinance
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    # Ensure standard column names
    col_map = {}
    for col in data.columns:
        cl = str(col).lower().strip()
        if cl == "open":
            col_map[col] = "Open"
        elif cl == "high":
            col_map[col] = "High"
        elif cl == "low":
            col_map[col] = "Low"
        elif cl == "close":
            col_map[col] = "Close"
        elif cl == "volume":
            col_map[col] = "Volume"
    data.rename(columns=col_map, inplace=True)

    required = ["Open", "High", "Low", "Close", "Volume"]
    for r in required:
        if r not in data.columns:
            raise ValueError(f"Missing column: {r}")

    return data[required].copy()


def engineer_features(data: pd.DataFrame) -> pd.DataFrame:
    """Add features for HMM training and technical indicators."""
    df = data.copy()

    # Core HMM features
    df["returns"] = df["Close"].pct_change()
    df["range"] = (df["High"] - df["Low"]) / df["Close"]
    df["volume_change"] = df["Volume"].pct_change()

    # Technical indicators
    df["SMA20"] = df["Close"].rolling(20).mean()
    df["SMA50"] = df["Close"].rolling(50).mean()

    # RSI
    delta = df["Close"].diff()
    gain = delta.where(delta > 0, 0.0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + rs))

    # ATR
    tr = pd.DataFrame({
        "hl": df["High"] - df["Low"],
        "hc": (df["High"] - df["Close"].shift(1)).abs(),
        "lc": (df["Low"] - df["Close"].shift(1)).abs(),
    }).max(axis=1)
    df["ATR"] = tr.rolling(14).mean()
    df["ATR_avg"] = tr.rolling(100).mean()

    # ADX
    plus_dm = df["High"].diff()
    minus_dm = -df["Low"].diff()
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0.0)
    atr14 = tr.rolling(14).mean().replace(0, np.nan)
    plus_di = 100 * (plus_dm.rolling(14).mean() / atr14)
    minus_di = 100 * (minus_dm.rolling(14).mean() / atr14)
    dx = (abs(plus_di - minus_di) / (plus_di + minus_di).replace(0, np.nan)) * 100
    df["ADX"] = dx.rolling(14).mean()

    # MACD
    ema12 = df["Close"].ewm(span=12).mean()
    ema26 = df["Close"].ewm(span=26).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_signal"] = df["MACD"].ewm(span=9).mean()

    # Volume average
    df["vol_avg"] = df["Volume"].rolling(20).mean()

    # Momentum
    df["momentum"] = df["Close"] - df["SMA20"]

    # Clean infinities
    df.replace([np.inf, -np.inf], np.nan, inplace=True)

    return df


def load_data(ticker: str = "BTC-USD", days: int = 730, interval: str = "1h") -> pd.DataFrame:
    """Full pipeline: fetch + engineer features."""
    raw = fetch_btc_data(ticker, days, interval)
    featured = engineer_features(raw)
    featured.dropna(inplace=True)
    return featured


if __name__ == "__main__":
    df = load_data(days=60, interval="1h")
    print(f"Loaded {len(df)} rows")
    print(df.tail(3))
    print(f"\nColumns: {list(df.columns)}")
