"""Send formatted trade signals to Telegram."""
from __future__ import annotations

import logging
import os

import requests

logger = logging.getLogger(__name__)


def is_configured() -> bool:
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN")) and bool(os.environ.get("TELEGRAM_CHAT_ID"))


def send_signal(message: str) -> dict:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return {"ok": False, "reason": "Telegram not configured. Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to backend/.env."}
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={"chat_id": chat_id, "text": message, "parse_mode": "Markdown", "disable_web_page_preview": True},
            timeout=10,
        )
        data = resp.json()
        return {"ok": bool(data.get("ok")), "data": data}
    except Exception as e:  # noqa: BLE001
        logger.error("Telegram send failed: %s", e)
        return {"ok": False, "reason": str(e)}


def format_signal(payload: dict) -> str:
    """Format a Smart Flow alert per the requested template."""
    ticker = payload.get("ticker", "?")
    index_name = payload.get("index", "?")
    signal = payload.get("signal", "NEUTRAL")
    direction_label = "صعود قوي" if signal == "STRONG_CALL" else ("هبوط قوي" if signal == "STRONG_PUT" else "متابعة")
    price = payload.get("price", 0)
    targets = payload.get("targets", [])
    stop = payload.get("stop_loss", 0)
    flow = payload.get("flow", {})
    options = payload.get("options", {})
    news = payload.get("news_headline", "—")
    reason = payload.get("ai_reason", "—")
    confidence = payload.get("confidence", 0)
    classification = "🟢 Strong CALL" if signal == "STRONG_CALL" else (
        "🔴 Strong PUT" if signal == "STRONG_PUT" else (
            "🟠 Watchlist" if signal == "WATCHLIST" else "⚪ Neutral"
        )
    )
    lines = [
        "🚨 *Smart Flow Alert*",
        f"📈 السهم: *{ticker}*",
        f"🏦 المؤشر: *{index_name}*",
        f"🔥 الاتجاه: {direction_label}",
        f"💰 السعر الحالي: ${price}",
        "🎯 الأهداف:",
    ]
    for i, t in enumerate(targets, 1):
        lines.append(f"  {i}- ${t}")
    lines.append(f"🛑 وقف الخسارة: ${stop}")
    lines.append("━━━━━━━━━━━━━━━")
    lines.append("📊 *تحليل السيولة:*")
    lines.append(f"  • المشترين: {flow.get('buyers_pct', '?')}%")
    lines.append(f"  • البائعين: {flow.get('sellers_pct', '?')}%")
    lines.append(f"  • قوة التدفق: {flow.get('strength', '?')}/100")
    lines.append("📈 *الترند:*")
    lines.append(f"  • EMA21: {payload.get('ema21', '?')}")
    lines.append(f"  • EMA50: {payload.get('ema50', '?')}")
    lines.append(f"  • VWAP: {payload.get('vwap', '?')}")
    lines.append("━━━━━━━━━━━━━━━")
    lines.append("🧠 *تحليل الخيارات:*")
    lines.append(f"  • نوع الصفقة: {'CALL' if signal == 'STRONG_CALL' else 'PUT'}")
    lines.append(f"  • Strike: ${options.get('most_active_strike', '?')}")
    lines.append(f"  • Expiry: {options.get('expiry', '?')}")
    lines.append(f"  • Open Interest: {options.get('open_interest', '?'):,}" if isinstance(options.get('open_interest'), int) else f"  • Open Interest: {options.get('open_interest', '?')}")
    lines.append(f"  • Unusual Activity: {'نعم' if options.get('unusual_activity') else 'لا'}")
    lines.append("━━━━━━━━━━━━━━━")
    lines.append(f"📰 الخبر المؤثر: {news}")
    lines.append(f"🧠 سبب التوصية: {reason}")
    lines.append(f"🎯 نسبة الثقة: {confidence}%")
    lines.append("━━━━━━━━━━━━━━━")
    lines.append(f"⚡ تصنيف الإشارة: {classification}")
    return "\n".join(lines)
