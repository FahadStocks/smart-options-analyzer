"""
AI Analysis using Claude Sonnet 4.5 via emergentintegrations.
Generates structured trading analysis for a stock + options + flow context.
"""
from __future__ import annotations

import json
import logging
import os
import uuid
from typing import Any

from emergentintegrations.llm.chat import LlmChat, UserMessage

logger = logging.getLogger(__name__)

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY", "")

SYSTEM_PROMPT = """You are an elite institutional-grade US stocks & options flow analyst. \
You produce concise, structured, high-conviction trade analyses for professional traders. \
You ALWAYS respond with valid compact JSON matching exactly the schema described below. \
Be direct, factual, no disclaimers, no preamble. Confidence MUST be a number 0-100 reflecting all signals.

JSON SCHEMA (strict):
{
  "entry_reason": str,           // 1-2 short sentences (Arabic + English mix OK if user's lang is Arabic)
  "trend_direction": str,         // one of: STRONG_UP | UP | RANGE | DOWN | STRONG_DOWN
  "liquidity_analysis": str,      // 1 sentence
  "buyers_vs_sellers": str,       // 1 sentence
  "institutional_accumulation": bool,
  "options_pressure": str,        // one of: HEAVY_CALL | LIGHT_CALL | BALANCED | LIGHT_PUT | HEAVY_PUT
  "news_sentiment": str,          // one of: POSITIVE | NEUTRAL | NEGATIVE
  "next_move_outlook": str,       // 1 sentence forecast
  "confidence": number,           // 0-100
  "verdict": str                  // one of: STRONG_CALL | STRONG_PUT | WATCHLIST | NEUTRAL
}
"""


async def analyze_stock(
    ticker: str,
    quote: dict,
    flow: dict,
    options: dict,
    classifier: dict,
    news_headline: str | None = None,
    language: str = "ar",
) -> dict[str, Any]:
    """Run Claude Sonnet 4.5 for deeper AI analysis. Falls back to heuristic on error."""
    if not EMERGENT_LLM_KEY:
        return _fallback(ticker, quote, flow, options, classifier, language)

    lang_label = "Arabic" if language == "ar" else "English"
    user_text = f"""Analyze {ticker} for an intraday options trade. Respond in {lang_label}. Use the schema strictly.

QUOTE: price={quote['price']} change_pct={quote['change_pct']}% volume={quote['volume']}
INDICATORS: rsi={quote['rsi']} ema21={quote['ema21']} ema50={quote['ema50']} vwap={quote['vwap']} macd_hist={quote['macd_hist']}
FLOW: buyers={flow['buyers_pct']}% sellers={flow['sellers_pct']}% trend={flow['trend']} strength={flow['strength']} liquidity_musd={flow['liquidity_musd']}
OPTIONS: pcr={options['put_call_ratio']} iv={options['implied_volatility']} gamma={options['gamma']} delta={options['delta']} unusual={options['unusual_activity']} most_active_strike={options['most_active_strike']} expiry={options['expiry']}
PRECLASS: signal={classifier['signal']} pre_confidence={classifier['confidence']}
NEWS_HEADLINE: {news_headline or 'None'}

Respond with ONLY the JSON object — no markdown fences, no extra text."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"analysis-{ticker}-{uuid.uuid4()}",
            system_message=SYSTEM_PROMPT,
        ).with_model("anthropic", "claude-sonnet-4-5-20250929")
        response = await chat.send_message(UserMessage(text=user_text))
        text = response.strip()
        # Strip code fences if any
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
        # Find first { and last }
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            text = text[start: end + 1]
        data = json.loads(text)
        # Validate keys, fill defaults
        return _normalize(data, classifier)
    except Exception as e:  # noqa: BLE001
        logger.warning("AI analysis failed for %s: %s -- using fallback", ticker, e)
        return _fallback(ticker, quote, flow, options, classifier, language)


def _normalize(data: dict, classifier: dict) -> dict:
    return {
        "entry_reason": str(data.get("entry_reason", "")),
        "trend_direction": str(data.get("trend_direction", "RANGE")),
        "liquidity_analysis": str(data.get("liquidity_analysis", "")),
        "buyers_vs_sellers": str(data.get("buyers_vs_sellers", "")),
        "institutional_accumulation": bool(data.get("institutional_accumulation", False)),
        "options_pressure": str(data.get("options_pressure", "BALANCED")),
        "news_sentiment": str(data.get("news_sentiment", "NEUTRAL")),
        "next_move_outlook": str(data.get("next_move_outlook", "")),
        "confidence": float(data.get("confidence", classifier.get("confidence", 50))),
        "verdict": str(data.get("verdict", classifier.get("signal", "NEUTRAL"))),
    }


def _fallback(ticker: str, quote: dict, flow: dict, options: dict, classifier: dict, language: str) -> dict:
    """Heuristic fallback when LLM is unavailable."""
    is_ar = language == "ar"
    pct = quote["change_pct"]
    bull = flow["buyers_pct"]
    sig = classifier["signal"]

    if sig == "STRONG_CALL":
        entry_ar = f"تدفق شراء قوي مع كسر السهم لمتوسط EMA21 ودعم VWAP، نشاط Calls غير طبيعي عند {options['most_active_strike']}."
        entry_en = f"Strong buy flow above EMA21 with VWAP support; unusual Call activity at {options['most_active_strike']}."
        outlook_ar = "نتوقع استمرار الزخم الصعودي مع اختبار الهدف الأول خلال جلسات قليلة."
        outlook_en = "Bullish momentum likely to continue toward T1 within a few sessions."
        op = "HEAVY_CALL"
        news = "POSITIVE"
    elif sig == "STRONG_PUT":
        entry_ar = f"تدفق بيع كثيف وكسر EMA21 لأسفل مع نشاط Puts قوي عند {options['most_active_strike']}."
        entry_en = f"Heavy sell flow with EMA21 breakdown; aggressive Put activity at {options['most_active_strike']}."
        outlook_ar = "نتوقع ضغط بيعي مستمر إلى أن يلامس الهدف الأول."
        outlook_en = "Persistent selling pressure expected toward T1."
        op = "HEAVY_PUT"
        news = "NEGATIVE"
    elif sig == "WATCHLIST":
        entry_ar = "السهم في منطقة تجميع/توزيع — يحتاج تأكيد قبل الدخول."
        entry_en = "Stock in accumulation/distribution zone — awaiting confirmation."
        outlook_ar = "حركة جانبية محتملة قبل الانفجار في اتجاه واضح."
        outlook_en = "Likely consolidation before a directional breakout."
        op = "BALANCED"
        news = "NEUTRAL"
    else:
        entry_ar = "إشارات متعارضة، لا توجد قناعة كافية للدخول حالياً."
        entry_en = "Mixed signals — no high-conviction setup."
        outlook_ar = "حركة عشوائية متوقعة بدون اتجاه واضح."
        outlook_en = "Choppy action expected with no clear direction."
        op = "BALANCED"
        news = "NEUTRAL"

    liq_ar = f"سيولة {flow['liquidity_musd']:.1f}M$ مع قوة {flow['strength']}/100."
    liq_en = f"Liquidity {flow['liquidity_musd']:.1f}M$ — strength {flow['strength']}/100."
    bvs_ar = f"المشترون {bull:.1f}% مقابل البائعين {flow['sellers_pct']:.1f}%، تغير {pct:+.2f}%."
    bvs_en = f"Buyers {bull:.1f}% vs Sellers {flow['sellers_pct']:.1f}% — change {pct:+.2f}%."

    return {
        "entry_reason": entry_ar if is_ar else entry_en,
        "trend_direction": flow["trend"],
        "liquidity_analysis": liq_ar if is_ar else liq_en,
        "buyers_vs_sellers": bvs_ar if is_ar else bvs_en,
        "institutional_accumulation": flow["liquidity_musd"] > 800 and bull > 55,
        "options_pressure": op,
        "news_sentiment": news,
        "next_move_outlook": outlook_ar if is_ar else outlook_en,
        "confidence": classifier["confidence"],
        "verdict": classifier["signal"],
    }
