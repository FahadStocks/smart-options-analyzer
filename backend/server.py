"""
Smart US Stocks Heatmap & Options Flow API.
"""
from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from services.market_data import (  # noqa: E402
    INDEX_TICKERS,
    get_index_heatmap,
    get_market_sentiment,
    get_meme_and_pump_alerts,
    get_stock_detail,
)
from services.ai_analysis import analyze_stock  # noqa: E402
from services.news_service import fetch_market_news, headline_for_ticker  # noqa: E402
from services.telegram_service import format_signal, is_configured, send_signal  # noqa: E402

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

# ---------------------------------------------------------------------------
# Mongo
# ---------------------------------------------------------------------------
mongo_url = os.environ["MONGO_URL"]
mongo_client = AsyncIOMotorClient(mongo_url)
db = mongo_client[os.environ["DB_NAME"]]

# ---------------------------------------------------------------------------
# FastAPI setup
# ---------------------------------------------------------------------------
app = FastAPI(title="Smart Flow Heatmap API")
api_router = APIRouter(prefix="/api")


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class TelegramRequest(BaseModel):
    ticker: str
    index: str = "NASDAQ"
    language: str = "ar"


class AnalysisRequest(BaseModel):
    ticker: str
    language: str = "ar"


class RecommendationRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    ticker: str
    signal: str
    confidence: float
    price: float
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@api_router.get("/")
async def root():
    return {
        "service": "Smart Flow Heatmap",
        "status": "live",
        "indices": list(INDEX_TICKERS.keys()),
        "telegram_configured": is_configured(),
    }


@api_router.get("/heatmap/{index}")
async def heatmap(index: str):
    idx = index.upper()
    if idx not in INDEX_TICKERS:
        raise HTTPException(status_code=404, detail=f"Unknown index '{index}'. Use: {list(INDEX_TICKERS)}")
    rows = get_index_heatmap(idx)
    return {
        "index": idx,
        "count": len(rows),
        "stocks": rows,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@api_router.get("/stock/{ticker}")
async def stock_detail(ticker: str):
    try:
        return get_stock_detail(ticker)
    except Exception as e:  # noqa: BLE001
        logger.exception("stock_detail failed for %s", ticker)
        raise HTTPException(status_code=500, detail=str(e)) from e


@api_router.post("/stock/analyze")
async def stock_analyze(req: AnalysisRequest):
    detail = get_stock_detail(req.ticker)
    quote = detail["quote"]
    flow = detail["flow"]
    options = detail["options"]
    classifier = detail["signal"]
    headline = headline_for_ticker(req.ticker)
    ai = await analyze_stock(req.ticker, quote, flow, options, classifier, headline, req.language)

    # Persist a recommendation record (best-effort, ignore failures)
    try:
        rec = RecommendationRecord(
            ticker=req.ticker.upper(),
            signal=ai.get("verdict", classifier["signal"]),
            confidence=float(ai.get("confidence", classifier["confidence"])),
            price=quote["price"],
        )
        await db.recommendations.insert_one(rec.model_dump())
    except Exception as e:  # noqa: BLE001
        logger.warning("Could not save recommendation: %s", e)

    return {
        "ticker": req.ticker.upper(),
        "quote": quote,
        "flow": flow,
        "options": options,
        "classifier": classifier,
        "ai": ai,
        "news_headline": headline,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@api_router.get("/recommendations")
async def recommendations(
    signal: str | None = Query(None, description="STRONG_CALL | STRONG_PUT | WATCHLIST | NEUTRAL"),
    min_confidence: float = Query(80, ge=0, le=100),
    index: str = Query("SP500"),
):
    rows = get_index_heatmap(index)
    filtered: list[dict[str, Any]] = []
    for r in rows:
        if r["confidence"] < min_confidence:
            continue
        if signal and r["signal"] != signal.upper():
            continue
        filtered.append(r)
    filtered.sort(key=lambda x: x["confidence"], reverse=True)
    return {
        "index": index.upper(),
        "filter": {"signal": signal, "min_confidence": min_confidence},
        "count": len(filtered),
        "recommendations": filtered,
    }


@api_router.get("/recommendations/history")
async def recommendations_history(limit: int = 30):
    cursor = db.recommendations.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
    items = await cursor.to_list(length=limit)
    return {"count": len(items), "items": items}


@api_router.get("/market/sentiment")
async def sentiment():
    return get_market_sentiment()


@api_router.get("/alerts/meme-pump")
async def meme_pump_alerts():
    return get_meme_and_pump_alerts()


@api_router.get("/news")
async def news(limit: int = 20):
    return {"count": limit, "items": fetch_market_news(limit)}


@api_router.post("/telegram/send")
async def telegram_send(req: TelegramRequest):
    """Build Smart-Flow alert from current technicals + classifier (fast — no LLM)."""
    detail = get_stock_detail(req.ticker)
    quote = detail["quote"]
    flow = detail["flow"]
    options = detail["options"]
    classifier = detail["signal"]
    headline = headline_for_ticker(req.ticker)

    # Heuristic short reason – avoids extra Claude call for instant send
    sig = classifier["signal"]
    if sig == "STRONG_CALL":
        reason = "تدفق شراء قوي مع كسر EMA21 ودعم VWAP وضغط Calls."
    elif sig == "STRONG_PUT":
        reason = "تدفق بيعي كثيف مع كسر EMA21 لأسفل وضغط Puts قوي."
    elif sig == "WATCHLIST":
        reason = "السهم في منطقة تجميع/توزيع — ينتظر تأكيد الاتجاه."
    else:
        reason = "إشارات متعارضة — لا توجد قناعة كافية حالياً."

    payload = {
        "ticker": req.ticker.upper(),
        "index": req.index.upper(),
        "signal": classifier["signal"],
        "price": quote["price"],
        "targets": classifier["targets"],
        "stop_loss": classifier["stop_loss"],
        "flow": flow,
        "options": options,
        "ema21": quote["ema21"],
        "ema50": quote["ema50"],
        "vwap": quote["vwap"],
        "news_headline": headline or "—",
        "ai_reason": reason,
        "confidence": classifier["confidence"],
    }
    message = format_signal(payload)
    result = send_signal(message)
    return {"sent": result.get("ok", False), "details": result, "message": message}


# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    mongo_client.close()
