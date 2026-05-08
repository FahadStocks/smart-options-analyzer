# Smart Flow Heatmap — PRD

## Original Problem Statement (Arabic)
منصة احترافية مباشرة (Live Dashboard) تعرض خريطة حرارية تفاعلية للأسهم الأمريكية داخل المؤشرات (Dow Jones, Nasdaq, S&P 500) مع تحديث مباشر، تحليل ذكاء اصطناعي للأسهم وعقود الخيارات (Options Flow)، تصنيف التوصيات (Strong CALL/PUT/Watchlist/Neutral)، تنبيهات Smart Flow، تكامل تلقرام، Fear & Greed Index، Meme Stocks، Pump & Dump.

## Architecture
- **Backend**: FastAPI (Python) at port 8001
  - `services/market_data.py` — yfinance live quotes + EMA21/EMA50/RSI/MACD/VWAP indicators + synthetic Options chain + flow & signal classifier
  - `services/ai_analysis.py` — Claude Sonnet 4.5 via emergentintegrations (Arabic & English)
  - `services/news_service.py` — MarketWatch / Benzinga / Yahoo Finance RSS
  - `services/telegram_service.py` — Telegram bot broadcaster
- **Frontend**: React 19 + Tailwind + Shadcn UI, RTL/LTR (AR/EN)
  - Dark trading-floor aesthetic (Archetype: Performance Pro)
  - IBM Plex Sans Arabic + JetBrains Mono fonts
- **Database**: MongoDB — recommendations history collection

## Implemented (2026-02)
- Live heatmap for DOW / NASDAQ / SP500 (≥30 stocks each, color-coded by flow)
- Real Yahoo Finance prices + technical indicators
- AI-powered analysis with Claude Sonnet 4.5 (Arabic + English)
- Stock Detail Modal (3 tabs: AI Analysis, Options Flow, Targets/Stop)
- Recommendations panel (Strong CALL/PUT, sorted by confidence)
- Filter Bar (min confidence, classification, direction)
- KPI bar: Fear & Greed gauge, Market Strength, Nasdaq Strength, Top Gainers/Losers
- Live ticker tape (auto-scrolling)
- News panel (real RSS feeds)
- Meme Stocks / Pump & Dump / Institutional Flow alert sections
- Telegram broadcast button (formatted Smart Flow Alert per spec)
- Auto-refresh every 15s with sound alert toggle for new strong signals
- Language toggle (AR / EN) with full RTL support
- Recommendations history persisted to MongoDB

## Backlog
- P1: Allow user to add custom watchlist tickers
- P1: Plug Finnhub / Alpha Vantage / FMP for real options chain (currently synthetic)
- P2: Charts (price line + EMA overlay) inside detail modal
- P2: Per-stock historical AI memory (ride-along context for repeated queries)
- P2: User auth + saved alerts + email notifications

## Personas
- Day traders / options swing traders watching US markets
- Arabic-speaking retail traders (RTL UX is first-class)

## Key Endpoints
- GET /api/heatmap/{DOW|NASDAQ|SP500}
- GET /api/stock/{ticker}
- POST /api/stock/analyze {ticker, language}
- GET /api/recommendations?signal=&min_confidence=&index=
- GET /api/recommendations/history
- GET /api/market/sentiment
- GET /api/news?limit=
- GET /api/alerts/meme-pump
- POST /api/telegram/send {ticker, index, language}
