"""
News service – pulls headlines from MarketWatch / Benzinga RSS feeds.
Falls back to curated mock headlines if RSS unreachable.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

import feedparser

logger = logging.getLogger(__name__)

FEEDS = [
    ("MarketWatch", "https://www.marketwatch.com/rss/topstories"),
    ("MarketWatch Markets", "https://feeds.content.dowjones.io/public/rss/mw_marketpulse"),
    ("Benzinga", "https://www.benzinga.com/feed"),
    ("Yahoo Finance", "https://finance.yahoo.com/news/rssindex"),
]

_CACHE: dict[str, Any] = {"value": None, "expires_at": 0.0}


def fetch_market_news(limit: int = 25) -> list[dict]:
    if _CACHE["value"] is not None and _CACHE["expires_at"] > time.time():
        return _CACHE["value"][:limit]

    items: list[dict] = []
    for source, url in FEEDS:
        try:
            parsed = feedparser.parse(url)
            for entry in parsed.entries[:10]:
                items.append({
                    "source": source,
                    "title": entry.get("title", ""),
                    "link": entry.get("link", ""),
                    "summary": entry.get("summary", "")[:240],
                    "published": entry.get("published", ""),
                })
        except Exception as e:  # noqa: BLE001
            logger.warning("RSS fail %s: %s", source, e)

    if not items:
        items = _fallback_news()

    items = items[:60]
    _CACHE["value"] = items
    _CACHE["expires_at"] = time.time() + 120
    return items[:limit]


def _fallback_news() -> list[dict]:
    now = datetime.now(timezone.utc).isoformat()
    return [
        {"source": "MarketWatch", "title": "Nasdaq surges as tech megacaps rally on AI demand",
         "link": "#", "summary": "Big tech leads broad market gains amid renewed AI optimism.",
         "published": now},
        {"source": "Benzinga", "title": "Unusual options activity spotted in NVDA, AAPL",
         "link": "#", "summary": "Unusual call sweeps detected in NVDA and AAPL ahead of earnings.",
         "published": now},
        {"source": "Yahoo Finance", "title": "Fed minutes hint at slower rate path",
         "link": "#", "summary": "Markets react positively to dovish Fed minutes.",
         "published": now},
        {"source": "MarketWatch", "title": "Tesla deliveries beat estimates, stock pops",
         "link": "#", "summary": "TSLA jumps after delivery beat.",
         "published": now},
        {"source": "Benzinga", "title": "Retail traders pile into meme stocks again",
         "link": "#", "summary": "GME, AMC see renewed retail interest.",
         "published": now},
    ]


def headline_for_ticker(ticker: str) -> str | None:
    items = fetch_market_news(50)
    upper = ticker.upper()
    for it in items:
        if upper in it["title"].upper():
            return it["title"]
    return None
