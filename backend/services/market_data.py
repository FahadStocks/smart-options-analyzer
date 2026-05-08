"""
Market Data Service
- Live data from Yahoo Finance via yfinance
- Technical indicators: EMA21, EMA50, RSI, MACD, VWAP
- Synthetic but realistic Options/Order-Flow data layered on top of real prices
- In-memory cache with TTL to avoid throttling
"""
from __future__ import annotations

import logging
import math
import random
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Index Constituents (curated subset – top liquid names per index)
# ---------------------------------------------------------------------------
INDEX_TICKERS: dict[str, list[str]] = {
    "DOW": [
        "AAPL", "MSFT", "JPM", "V", "WMT", "PG", "JNJ", "UNH", "HD", "MA",
        "DIS", "MRK", "CVX", "KO", "MCD", "CSCO", "AMGN", "CRM", "IBM", "NKE",
        "AXP", "BA", "CAT", "GS", "HON", "MMM", "TRV", "VZ", "WBA", "DOW",
    ],
    "NASDAQ": [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "AVGO", "COST", "ADBE",
        "PEP", "NFLX", "AMD", "INTC", "CSCO", "QCOM", "TXN", "AMAT", "MU", "INTU",
        "ISRG", "BKNG", "ADI", "VRTX", "GILD", "REGN", "LRCX", "MDLZ", "PANW", "PYPL",
    ],
    "SP500": [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "BRK-B", "TSLA", "AVGO", "JPM",
        "LLY", "V", "UNH", "XOM", "MA", "JNJ", "PG", "HD", "MRK", "COST",
        "ABBV", "WMT", "CVX", "BAC", "KO", "PEP", "ADBE", "AMD", "CRM", "TMO",
        "CSCO", "PFE", "MCD", "ABT", "DHR", "ACN", "NFLX", "LIN", "CMCSA", "WFC",
    ],
}

# Sector mapping (used for grouping & color tone variations)
SECTOR_MAP: dict[str, str] = {
    "AAPL": "Technology", "MSFT": "Technology", "GOOGL": "Technology", "AMZN": "Consumer",
    "NVDA": "Technology", "META": "Technology", "TSLA": "Consumer", "AVGO": "Technology",
    "JPM": "Financials", "V": "Financials", "MA": "Financials", "BAC": "Financials",
    "GS": "Financials", "WFC": "Financials", "AXP": "Financials", "BRK-B": "Financials",
    "JNJ": "Healthcare", "UNH": "Healthcare", "LLY": "Healthcare", "PFE": "Healthcare",
    "MRK": "Healthcare", "ABBV": "Healthcare", "TMO": "Healthcare", "ABT": "Healthcare",
    "DHR": "Healthcare", "AMGN": "Healthcare", "ISRG": "Healthcare", "VRTX": "Healthcare",
    "GILD": "Healthcare", "REGN": "Healthcare",
    "WMT": "Consumer", "PG": "Consumer", "KO": "Consumer", "PEP": "Consumer",
    "MCD": "Consumer", "COST": "Consumer", "NKE": "Consumer", "HD": "Consumer",
    "DIS": "Consumer", "MDLZ": "Consumer", "BKNG": "Consumer",
    "XOM": "Energy", "CVX": "Energy",
    "BA": "Industrials", "CAT": "Industrials", "HON": "Industrials", "MMM": "Industrials",
    "TRV": "Industrials", "DOW": "Industrials",
    "VZ": "Communications", "CMCSA": "Communications", "NFLX": "Communications",
    "T": "Communications",
    "CSCO": "Technology", "IBM": "Technology", "INTC": "Technology", "QCOM": "Technology",
    "TXN": "Technology", "AMAT": "Technology", "MU": "Technology", "INTU": "Technology",
    "ADBE": "Technology", "CRM": "Technology", "AMD": "Technology", "ADI": "Technology",
    "LRCX": "Technology", "PANW": "Technology", "PYPL": "Technology", "ACN": "Technology",
    "WBA": "Healthcare", "LIN": "Materials",
}

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
@dataclass
class _CacheEntry:
    value: Any
    expires_at: float


_cache: dict[str, _CacheEntry] = {}


def _cache_get(key: str):
    entry = _cache.get(key)
    if entry and entry.expires_at > time.time():
        return entry.value
    return None


def _cache_set(key: str, value: Any, ttl: int = 30):
    _cache[key] = _CacheEntry(value=value, expires_at=time.time() + ttl)


# ---------------------------------------------------------------------------
# Technical Indicators
# ---------------------------------------------------------------------------
def _ema(series: pd.Series, period: int) -> float:
    if len(series) < period:
        return float(series.iloc[-1]) if len(series) else 0.0
    return float(series.ewm(span=period, adjust=False).mean().iloc[-1])


def _rsi(series: pd.Series, period: int = 14) -> float:
    if len(series) < period + 1:
        return 50.0
    delta = series.diff().dropna()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, 1e-9)
    rsi = 100 - (100 / (1 + rs))
    val = float(rsi.iloc[-1])
    return val if not math.isnan(val) else 50.0


def _macd(series: pd.Series) -> dict[str, float]:
    if len(series) < 26:
        return {"macd": 0.0, "signal": 0.0, "hist": 0.0}
    ema12 = series.ewm(span=12, adjust=False).mean()
    ema26 = series.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    hist = macd_line - signal_line
    return {
        "macd": float(macd_line.iloc[-1]),
        "signal": float(signal_line.iloc[-1]),
        "hist": float(hist.iloc[-1]),
    }


def _vwap(df: pd.DataFrame) -> float:
    if df.empty or "Volume" not in df.columns:
        return 0.0
    typical = (df["High"] + df["Low"] + df["Close"]) / 3.0
    vol = df["Volume"].replace(0, 1)
    val = float((typical * vol).sum() / vol.sum())
    return val


# ---------------------------------------------------------------------------
# Live Quote Fetch (batch)
# ---------------------------------------------------------------------------
def fetch_batch_quotes(tickers: list[str]) -> dict[str, dict]:
    """Fetch live intraday data for a batch of tickers using yfinance."""
    cache_key = f"batch::{','.join(sorted(tickers))}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    result: dict[str, dict] = {}
    try:
        # 1-day, 5-min interval gives intraday VWAP & EMA materials
        data = yf.download(
            tickers=tickers,
            period="5d",
            interval="15m",
            group_by="ticker",
            progress=False,
            threads=True,
            auto_adjust=False,
        )
        for tkr in tickers:
            try:
                if len(tickers) == 1:
                    df = data
                else:
                    df = data[tkr] if tkr in data.columns.get_level_values(0) else None
                if df is None or df.empty:
                    raise ValueError("no data")
                df = df.dropna()
                if df.empty:
                    raise ValueError("empty")
                close = df["Close"].astype(float)
                last = float(close.iloc[-1])
                # daily change vs prior day close
                day_open = float(df["Open"].iloc[0]) if len(df) else last
                pct = ((last - day_open) / day_open) * 100.0 if day_open else 0.0
                volume = int(df["Volume"].sum())
                ema21 = _ema(close, 21)
                ema50 = _ema(close, 50)
                rsi = _rsi(close)
                macd = _macd(close)
                vwap = _vwap(df)
                result[tkr] = {
                    "ticker": tkr,
                    "price": round(last, 2),
                    "change_pct": round(pct, 2),
                    "volume": volume,
                    "ema21": round(ema21, 2),
                    "ema50": round(ema50, 2),
                    "rsi": round(rsi, 2),
                    "macd": round(macd["macd"], 4),
                    "macd_signal": round(macd["signal"], 4),
                    "macd_hist": round(macd["hist"], 4),
                    "vwap": round(vwap, 2),
                    "is_live": True,
                }
            except Exception as e:  # noqa: BLE001
                logger.warning("yf failed for %s: %s -- using synthetic", tkr, e)
                result[tkr] = _synthetic_quote(tkr)
    except Exception as e:  # noqa: BLE001
        logger.warning("Batch yf failed: %s -- using synthetic for all", e)
        for tkr in tickers:
            result[tkr] = _synthetic_quote(tkr)

    _cache_set(cache_key, result, ttl=20)
    return result


def _synthetic_quote(ticker: str) -> dict:
    """Fallback realistic synthetic quote when yfinance is unavailable."""
    seed = sum(ord(c) for c in ticker)
    rng = random.Random(seed + int(time.time() // 30))
    base_price = 50 + (seed % 350) + rng.uniform(-10, 10)
    pct = rng.uniform(-4.5, 4.5)
    price = round(base_price * (1 + pct / 100), 2)
    return {
        "ticker": ticker,
        "price": price,
        "change_pct": round(pct, 2),
        "volume": rng.randint(500_000, 80_000_000),
        "ema21": round(price * (1 + rng.uniform(-0.01, 0.01)), 2),
        "ema50": round(price * (1 + rng.uniform(-0.02, 0.02)), 2),
        "rsi": round(rng.uniform(25, 80), 2),
        "macd": round(rng.uniform(-2, 2), 4),
        "macd_signal": round(rng.uniform(-2, 2), 4),
        "macd_hist": round(rng.uniform(-1, 1), 4),
        "vwap": round(price * (1 + rng.uniform(-0.005, 0.005)), 2),
        "is_live": False,
    }


# ---------------------------------------------------------------------------
# Order-flow / liquidity / heat scoring
# ---------------------------------------------------------------------------
def derive_flow(quote: dict) -> dict:
    """Derive synthetic but logically-tied order-flow data from real quote."""
    seed = sum(ord(c) for c in quote["ticker"]) + int(time.time() // 30)
    rng = random.Random(seed)

    pct = quote["change_pct"]
    rsi = quote["rsi"]
    macd_hist = quote["macd_hist"]
    price = quote["price"]
    ema21 = quote["ema21"]
    ema50 = quote["ema50"]
    vwap = quote["vwap"]

    # Buyer / Seller pressure heuristic
    bull_bias = 0.5
    if pct > 0:
        bull_bias += min(pct / 10, 0.25)
    else:
        bull_bias += max(pct / 10, -0.25)
    if rsi > 60:
        bull_bias += 0.08
    elif rsi < 40:
        bull_bias -= 0.08
    if macd_hist > 0:
        bull_bias += 0.05
    else:
        bull_bias -= 0.05
    bull_bias = max(0.15, min(0.85, bull_bias + rng.uniform(-0.05, 0.05)))

    buyers_pct = round(bull_bias * 100, 1)
    sellers_pct = round(100 - buyers_pct, 1)

    # Volume delta
    vol_delta = int(quote["volume"] * (bull_bias - 0.5) * 2)

    # Liquidity flow (in $M)
    liq = round((quote["volume"] * price) / 1_000_000, 2)

    # Trend alignment
    if price > ema21 > ema50:
        trend = "STRONG_UP"
    elif price > ema21 and price > vwap:
        trend = "UP"
    elif price < ema21 < ema50:
        trend = "STRONG_DOWN"
    elif price < ema21 and price < vwap:
        trend = "DOWN"
    else:
        trend = "RANGE"

    # Heat type for cell coloring
    abs_pct = abs(pct)
    if abs_pct < 0.4 and abs(buyers_pct - sellers_pct) < 8:
        heat_type = "LIQUIDITY"  # blue
    elif abs_pct >= 1.2 and pct > 0:
        heat_type = "BUY_FLOW"  # green
    elif abs_pct >= 1.2 and pct < 0:
        heat_type = "SELL_FLOW"  # red
    else:
        heat_type = "VOLATILITY"  # orange

    # Strength score 0-100
    strength = 0
    strength += min(abs_pct * 12, 35)
    strength += (abs(buyers_pct - 50) / 50) * 25
    strength += min(abs(macd_hist) * 18, 15)
    if trend in ("STRONG_UP", "STRONG_DOWN"):
        strength += 15
    strength += rng.uniform(0, 10)
    strength = round(min(98, max(5, strength)), 1)

    return {
        "buyers_pct": buyers_pct,
        "sellers_pct": sellers_pct,
        "volume_delta": vol_delta,
        "liquidity_musd": liq,
        "trend": trend,
        "heat_type": heat_type,
        "strength": strength,
    }


# ---------------------------------------------------------------------------
# Options Flow
# ---------------------------------------------------------------------------
def synthesize_options(quote: dict, flow: dict) -> dict:
    seed = sum(ord(c) for c in quote["ticker"]) + int(time.time() // 60)
    rng = random.Random(seed)

    price = quote["price"]
    strikes = []
    for offset in (-0.04, -0.02, 0.0, 0.02, 0.04, 0.06):
        strikes.append(round(price * (1 + offset), 1))

    bull = flow["buyers_pct"] / 100
    base_calls = int(rng.randint(8_000, 80_000) * (0.5 + bull))
    base_puts = int(rng.randint(8_000, 80_000) * (1.5 - bull))
    pcr = round(base_puts / max(base_calls, 1), 2)

    most_active_strike = strikes[rng.randint(2, 4) if bull > 0.55 else rng.randint(0, 3)]
    expiry = (datetime.now(timezone.utc) + timedelta(days=rng.choice([3, 7, 14, 21, 30]))).strftime("%Y-%m-%d")
    iv = round(rng.uniform(22, 95), 1)
    gamma = round(rng.uniform(0.005, 0.085), 3)
    delta = round(rng.uniform(0.25, 0.78), 2) if bull > 0.5 else round(-rng.uniform(0.25, 0.78), 2)
    open_interest = int(rng.randint(15_000, 800_000))
    unusual = (base_calls + base_puts) > 100_000 and abs(pcr - 1) > 0.4

    chain = []
    for s in strikes:
        cv = int(rng.randint(500, 12_000) * (0.5 + bull))
        pv = int(rng.randint(500, 12_000) * (1.5 - bull))
        chain.append({
            "strike": s,
            "call_volume": cv,
            "put_volume": pv,
            "open_interest": int(rng.randint(2_000, 200_000)),
            "iv": round(rng.uniform(20, 110), 1),
        })

    return {
        "call_volume": base_calls,
        "put_volume": base_puts,
        "put_call_ratio": pcr,
        "open_interest": open_interest,
        "implied_volatility": iv,
        "gamma": gamma,
        "delta": delta,
        "most_active_strike": most_active_strike,
        "expiry": expiry,
        "unusual_activity": unusual,
        "chain": chain,
    }


# ---------------------------------------------------------------------------
# Recommendation classifier
# ---------------------------------------------------------------------------
def classify_signal(quote: dict, flow: dict, options: dict) -> dict:
    pct = quote["change_pct"]
    rsi = quote["rsi"]
    macd_hist = quote["macd_hist"]
    bull = flow["buyers_pct"]
    trend = flow["trend"]
    pcr = options["put_call_ratio"]
    unusual = options["unusual_activity"]

    confidence = 50.0
    signal = "NEUTRAL"

    bullish_conditions = [
        pct > 0.8,
        bull > 58,
        macd_hist > 0,
        trend in ("UP", "STRONG_UP"),
        pcr < 0.85,
        rsi > 50 and rsi < 75,
        unusual,
    ]
    bearish_conditions = [
        pct < -0.8,
        bull < 42,
        macd_hist < 0,
        trend in ("DOWN", "STRONG_DOWN"),
        pcr > 1.2,
        rsi < 50 and rsi > 25,
        unusual,
    ]

    bull_score = sum(bullish_conditions)
    bear_score = sum(bearish_conditions)

    if bull_score >= 5:
        signal = "STRONG_CALL"
        confidence = 80 + bull_score * 2
    elif bear_score >= 5:
        signal = "STRONG_PUT"
        confidence = 80 + bear_score * 2
    elif bull_score >= 3 or bear_score >= 3:
        signal = "WATCHLIST"
        confidence = 60 + max(bull_score, bear_score) * 3
    else:
        signal = "NEUTRAL"
        confidence = 40 + max(bull_score, bear_score) * 2

    confidence = min(98.0, round(confidence, 1))

    # Targets & stop
    price = quote["price"]
    if signal == "STRONG_CALL":
        targets = [round(price * 1.015, 2), round(price * 1.035, 2), round(price * 1.06, 2)]
        stop = round(price * 0.985, 2)
    elif signal == "STRONG_PUT":
        targets = [round(price * 0.985, 2), round(price * 0.965, 2), round(price * 0.94, 2)]
        stop = round(price * 1.015, 2)
    else:
        targets = [round(price * 1.01, 2), round(price * 1.025, 2), round(price * 1.04, 2)]
        stop = round(price * 0.98, 2)

    return {
        "signal": signal,
        "confidence": confidence,
        "targets": targets,
        "stop_loss": stop,
        "bull_score": bull_score,
        "bear_score": bear_score,
    }


# ---------------------------------------------------------------------------
# Public composite builders
# ---------------------------------------------------------------------------
def get_index_heatmap(index: str) -> list[dict]:
    index = index.upper()
    tickers = INDEX_TICKERS.get(index, INDEX_TICKERS["SP500"])
    quotes = fetch_batch_quotes(tickers)

    rows: list[dict] = []
    for tkr in tickers:
        q = quotes.get(tkr)
        if not q:
            continue
        flow = derive_flow(q)
        options = synthesize_options(q, flow)
        sig = classify_signal(q, flow, options)
        rows.append({
            **q,
            "sector": SECTOR_MAP.get(tkr, "Other"),
            "flow": flow,
            "options_summary": {
                "put_call_ratio": options["put_call_ratio"],
                "implied_volatility": options["implied_volatility"],
                "unusual_activity": options["unusual_activity"],
                "most_active_strike": options["most_active_strike"],
                "open_interest": options["open_interest"],
            },
            "signal": sig["signal"],
            "confidence": sig["confidence"],
        })
    return rows


def get_stock_detail(ticker: str) -> dict:
    ticker = ticker.upper()
    quotes = fetch_batch_quotes([ticker])
    q = quotes[ticker]
    flow = derive_flow(q)
    options = synthesize_options(q, flow)
    sig = classify_signal(q, flow, options)
    return {
        "quote": q,
        "sector": SECTOR_MAP.get(ticker, "Other"),
        "flow": flow,
        "options": options,
        "signal": sig,
    }


def get_market_sentiment() -> dict:
    """Compose Fear & Greed, Market Strength, Nasdaq Strength."""
    cache_key = "market::sentiment"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    sp_rows = get_index_heatmap("SP500")
    nasdaq_rows = get_index_heatmap("NASDAQ")

    def avg_change(rows: list[dict]) -> float:
        if not rows:
            return 0.0
        return sum(r["change_pct"] for r in rows) / len(rows)

    def bull_breadth(rows: list[dict]) -> float:
        if not rows:
            return 50.0
        bull = sum(1 for r in rows if r["change_pct"] > 0)
        return round((bull / len(rows)) * 100, 1)

    sp_avg = avg_change(sp_rows)
    nas_avg = avg_change(nasdaq_rows)
    sp_breadth = bull_breadth(sp_rows)
    nas_breadth = bull_breadth(nasdaq_rows)

    # Fear & Greed 0..100
    base_fg = 50 + sp_avg * 6 + (sp_breadth - 50) * 0.5
    fear_greed = round(max(2, min(98, base_fg)), 1)

    if fear_greed >= 75:
        fg_label = "EXTREME_GREED"
    elif fear_greed >= 60:
        fg_label = "GREED"
    elif fear_greed >= 45:
        fg_label = "NEUTRAL"
    elif fear_greed >= 25:
        fg_label = "FEAR"
    else:
        fg_label = "EXTREME_FEAR"

    # Market strength meter: combination of breadth + avg
    market_strength = round(max(0, min(100, 50 + sp_avg * 8 + (sp_breadth - 50) * 0.6)), 1)
    nasdaq_strength = round(max(0, min(100, 50 + nas_avg * 8 + (nas_breadth - 50) * 0.6)), 1)

    # Top movers (gainers / losers)
    sorted_rows = sorted(sp_rows, key=lambda r: r["change_pct"], reverse=True)
    top_gainers = sorted_rows[:5]
    top_losers = list(reversed(sorted_rows[-5:]))

    payload = {
        "fear_greed": fear_greed,
        "fear_greed_label": fg_label,
        "market_strength": market_strength,
        "nasdaq_strength": nasdaq_strength,
        "sp500_breadth": sp_breadth,
        "nasdaq_breadth": nas_breadth,
        "sp500_avg_change": round(sp_avg, 2),
        "nasdaq_avg_change": round(nas_avg, 2),
        "top_gainers": [
            {"ticker": r["ticker"], "change_pct": r["change_pct"], "price": r["price"]}
            for r in top_gainers
        ],
        "top_losers": [
            {"ticker": r["ticker"], "change_pct": r["change_pct"], "price": r["price"]}
            for r in top_losers
        ],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _cache_set(cache_key, payload, ttl=30)
    return payload


def get_meme_and_pump_alerts() -> dict:
    """Detect meme stocks (high volatility + retail frenzy) and pump & dump candidates."""
    cache_key = "alerts::meme_pump"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    rng = random.Random(int(time.time() // 60))
    meme_universe = ["GME", "AMC", "BBBY", "BB", "PLTR", "NOK", "RIVN", "DJT", "SOFI", "HOOD"]
    quotes = fetch_batch_quotes(meme_universe)

    meme_alerts: list[dict] = []
    pump_alerts: list[dict] = []
    institutional: list[dict] = []

    for tkr, q in quotes.items():
        flow = derive_flow(q)
        if abs(q["change_pct"]) > 3 and flow["strength"] > 65:
            meme_alerts.append({
                "ticker": tkr,
                "price": q["price"],
                "change_pct": q["change_pct"],
                "strength": flow["strength"],
                "social_score": round(rng.uniform(70, 99), 1),
                "alert": "Retail frenzy detected" if q["change_pct"] > 0 else "Heavy retail dump",
            })
        if q["change_pct"] > 8 and flow["buyers_pct"] > 70:
            pump_alerts.append({
                "ticker": tkr,
                "price": q["price"],
                "change_pct": q["change_pct"],
                "risk": "HIGH",
                "alert": "Possible Pump & Dump – verify fundamentals",
            })

    # Institutional flow on large caps with high liquidity
    inst_universe = ["AAPL", "MSFT", "NVDA", "GOOGL", "META", "AMZN", "TSLA", "JPM", "BRK-B", "AVGO"]
    inst_quotes = fetch_batch_quotes(inst_universe)
    for tkr, q in inst_quotes.items():
        flow = derive_flow(q)
        if flow["liquidity_musd"] > 800 and flow["strength"] > 70:
            institutional.append({
                "ticker": tkr,
                "price": q["price"],
                "change_pct": q["change_pct"],
                "liquidity_musd": flow["liquidity_musd"],
                "direction": "ACCUMULATION" if flow["buyers_pct"] > 55 else "DISTRIBUTION",
                "strength": flow["strength"],
            })

    payload = {
        "meme_stocks": meme_alerts[:8],
        "pump_dump": pump_alerts[:6],
        "institutional_flow": institutional[:8],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _cache_set(cache_key, payload, ttl=60)
    return payload
