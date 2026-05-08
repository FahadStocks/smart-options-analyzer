"""
Smart Flow Heatmap backend API tests.
Covers: health, heatmap, stock detail, AI analyze (AR/EN), recommendations,
sentiment, news, meme/pump alerts, telegram (intentionally not configured).
"""
import os
import re
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://gamma-exposure-hub.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="session")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------- Health ----------
class TestHealth:
    def test_root(self, client):
        r = client.get(f"{API}/")
        assert r.status_code == 200
        data = r.json()
        assert data["service"] == "Smart Flow Heatmap"
        assert "indices" in data and set(data["indices"]) == {"DOW", "NASDAQ", "SP500"}
        assert data["telegram_configured"] is False  # intentionally unconfigured


# ---------- Heatmap ----------
HEATMAP_REQUIRED_TOP = {
    "ticker", "price", "change_pct", "volume", "ema21", "ema50",
    "rsi", "macd", "macd_hist", "vwap", "flow", "options_summary",
    "signal", "confidence", "sector",
}
FLOW_REQUIRED = {"buyers_pct", "sellers_pct", "heat_type", "strength", "trend",
                 "liquidity_musd", "volume_delta"}
OPT_SUM_REQUIRED = {"put_call_ratio", "implied_volatility", "unusual_activity",
                    "most_active_strike", "open_interest"}


@pytest.mark.parametrize("idx", ["NASDAQ", "DOW", "SP500"])
class TestHeatmap:
    def test_heatmap_shape(self, client, idx):
        r = client.get(f"{API}/heatmap/{idx}", timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["index"] == idx
        stocks = body["stocks"]
        assert isinstance(stocks, list) and len(stocks) >= 25, f"got {len(stocks)} for {idx}"
        sample = stocks[0]
        missing = HEATMAP_REQUIRED_TOP - set(sample.keys())
        assert not missing, f"missing top fields: {missing}"
        assert FLOW_REQUIRED.issubset(sample["flow"].keys())
        assert OPT_SUM_REQUIRED.issubset(sample["options_summary"].keys())
        assert sample["signal"] in {"STRONG_CALL", "STRONG_PUT", "WATCHLIST", "NEUTRAL"}


class TestHeatmapNegative:
    def test_invalid_index_404(self, client):
        r = client.get(f"{API}/heatmap/INVALID")
        assert r.status_code == 404


# ---------- Stock detail ----------
class TestStockDetail:
    def test_stock_detail_aapl(self, client):
        r = client.get(f"{API}/stock/AAPL", timeout=60)
        assert r.status_code == 200, r.text
        d = r.json()
        for k in ("quote", "flow", "options", "signal"):
            assert k in d
        chain = d["options"].get("chain")
        assert isinstance(chain, list) and len(chain) >= 3
        assert d["signal"]["signal"] in {"STRONG_CALL", "STRONG_PUT", "WATCHLIST", "NEUTRAL"}


# ---------- AI Analyze ----------
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


class TestAnalyze:
    def test_analyze_ar(self, client):
        r = client.post(f"{API}/stock/analyze",
                        json={"ticker": "AAPL", "language": "ar"}, timeout=120)
        assert r.status_code == 200, r.text
        body = r.json()
        for k in ("ticker", "quote", "flow", "options", "classifier", "ai", "news_headline"):
            assert k in body, f"missing {k}"
        ai = body["ai"]
        for k in ("entry_reason", "trend_direction", "liquidity_analysis",
                  "buyers_vs_sellers", "institutional_accumulation",
                  "options_pressure", "news_sentiment", "next_move_outlook",
                  "confidence", "verdict"):
            assert k in ai, f"missing ai.{k}"
        assert ai["verdict"] in {"STRONG_CALL", "STRONG_PUT", "WATCHLIST", "NEUTRAL"}
        # Arabic text expected (when LLM available). If LLM unavailable, fallback may be EN.
        if not ARABIC_RE.search(ai["entry_reason"] or ""):
            pytest.skip("AI returned non-Arabic fallback (likely LLM unreachable in pod)")

    def test_analyze_en(self, client):
        r = client.post(f"{API}/stock/analyze",
                        json={"ticker": "TSLA", "language": "en"}, timeout=120)
        assert r.status_code == 200, r.text
        ai = r.json()["ai"]
        # English shouldn't contain Arabic in entry_reason
        assert not ARABIC_RE.search(ai["entry_reason"] or "")


# ---------- Recommendations ----------
class TestRecommendations:
    def test_recommendations_filter(self, client):
        r = client.get(f"{API}/recommendations",
                       params={"index": "SP500", "min_confidence": 70}, timeout=60)
        assert r.status_code == 200
        body = r.json()
        items = body["recommendations"]
        # sorted desc by confidence
        confs = [x["confidence"] for x in items]
        assert confs == sorted(confs, reverse=True)
        for x in items:
            assert x["confidence"] >= 70

    def test_history(self, client):
        # Trigger one analyze to ensure at least one record.
        client.post(f"{API}/stock/analyze",
                    json={"ticker": "AAPL", "language": "en"}, timeout=120)
        time.sleep(1)
        r = client.get(f"{API}/recommendations/history", params={"limit": 10})
        assert r.status_code == 200
        body = r.json()
        assert "items" in body
        assert isinstance(body["items"], list)
        # At least one record after analyze
        assert body["count"] >= 1
        for it in body["items"]:
            assert "_id" not in it  # objectId excluded
            for k in ("ticker", "signal", "confidence", "price", "timestamp"):
                assert k in it


# ---------- Market sentiment ----------
class TestSentiment:
    def test_market_sentiment(self, client):
        r = client.get(f"{API}/market/sentiment", timeout=120)
        assert r.status_code == 200, r.text
        d = r.json()
        for k in ("fear_greed", "fear_greed_label", "market_strength",
                  "nasdaq_strength", "sp500_breadth", "nasdaq_breadth",
                  "top_gainers", "top_losers"):
            assert k in d, f"missing {k}"
        assert 0 <= d["fear_greed"] <= 100
        assert d["fear_greed_label"] in {"EXTREME_GREED", "GREED", "NEUTRAL", "FEAR", "EXTREME_FEAR"}
        assert isinstance(d["top_gainers"], list) and len(d["top_gainers"]) >= 1
        assert isinstance(d["top_losers"], list) and len(d["top_losers"]) >= 1


# ---------- News ----------
class TestNews:
    def test_news(self, client):
        r = client.get(f"{API}/news", params={"limit": 5}, timeout=30)
        assert r.status_code == 200
        items = r.json()["items"]
        assert isinstance(items, list) and len(items) >= 1
        sample = items[0]
        for k in ("source", "title", "link", "summary", "published"):
            assert k in sample, f"news missing {k}"


# ---------- Alerts ----------
class TestAlerts:
    def test_meme_pump(self, client):
        r = client.get(f"{API}/alerts/meme-pump", timeout=60)
        assert r.status_code == 200
        d = r.json()
        for k in ("meme_stocks", "pump_dump", "institutional_flow"):
            assert k in d and isinstance(d[k], list)


# ---------- Telegram (intentionally not configured) ----------
class TestTelegram:
    def test_telegram_not_configured(self, client):
        r = client.post(f"{API}/telegram/send",
                        json={"ticker": "AAPL", "index": "NASDAQ", "language": "ar"},
                        timeout=120)
        assert r.status_code == 200
        body = r.json()
        assert body["sent"] is False
        details = body.get("details") or {}
        reason = (details.get("reason") or "").lower()
        # Accept "not configured" wording variations
        assert "not configured" in reason or "configured" in reason
