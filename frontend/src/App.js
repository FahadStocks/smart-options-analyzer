import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import "@/App.css";
import { Toaster } from "@/components/ui/sonner";
import { toast } from "sonner";

import TopBar from "@/components/TopBar";
import KPIBar from "@/components/KPIBar";
import IndexTabs from "@/components/IndexTabs";
import FilterBar from "@/components/FilterBar";
import HeatmapGrid from "@/components/HeatmapGrid";
import StockDetailModal from "@/components/StockDetailModal";
import RecommendationsPanel from "@/components/RecommendationsPanel";
import NewsPanel from "@/components/NewsPanel";
import MemeAndPumpPanel from "@/components/MemeAndPumpPanel";
import TickerTape from "@/components/TickerTape";

import { fetchHeatmap, fetchSentiment, fetchNews, fetchAlerts } from "@/lib/api";
import { useT } from "@/lib/i18n";

function playBeep() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = "sine";
    o.frequency.setValueAtTime(880, ctx.currentTime);
    o.frequency.exponentialRampToValueAtTime(440, ctx.currentTime + 0.18);
    g.gain.setValueAtTime(0.18, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.32);
    o.connect(g);
    g.connect(ctx.destination);
    o.start();
    o.stop(ctx.currentTime + 0.34);
  } catch (e) { /* ignore */ }
}

function formatTimeAgo(date) {
  if (!date) return "—";
  const sec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  return `${sec}s ago`;
}

export default function App() {
  const [language, setLanguage] = useState("ar");
  const [indexId, setIndexId] = useState("NASDAQ");
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [soundOn, setSoundOn] = useState(false);

  const [stocks, setStocks] = useState([]);
  const [sentiment, setSentiment] = useState(null);
  const [news, setNews] = useState([]);
  const [alerts, setAlerts] = useState(null);
  const [loadingHeatmap, setLoadingHeatmap] = useState(true);

  const [filters, setFilters] = useState({
    minConfidence: 0,
    signal: "ALL",
    direction: "ALL",
  });

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailTicker, setDetailTicker] = useState(null);

  const [lastUpdate, setLastUpdate] = useState(null);
  const [, forceTick] = useState(0);
  const seenSignalsRef = useRef(new Set());

  const t = useT(language);
  const dir = language === "ar" ? "rtl" : "ltr";

  // Apply RTL to <html>
  useEffect(() => {
    document.documentElement.setAttribute("dir", dir);
    document.documentElement.setAttribute("lang", language);
  }, [dir, language]);

  const playAlert = useCallback(() => {
    if (!soundOn) return;
    playBeep();
  }, [soundOn]);

  // Load heatmap
  const loadHeatmap = useCallback(async (idx) => {
    try {
      const data = await fetchHeatmap(idx);
      setStocks(data.stocks || []);
      setLastUpdate(new Date());

      // Detect new strong signals for sound + toast
      const newSignals = (data.stocks || []).filter(
        (s) => (s.signal === "STRONG_CALL" || s.signal === "STRONG_PUT") && s.confidence >= 85,
      );
      const fresh = [];
      newSignals.forEach((s) => {
        const key = `${s.ticker}-${s.signal}`;
        if (!seenSignalsRef.current.has(key)) {
          seenSignalsRef.current.add(key);
          fresh.push(s);
        }
      });
      if (fresh.length > 0) {
        playAlert();
        fresh.slice(0, 3).forEach((s) => {
          toast(`${s.signal === "STRONG_CALL" ? "🟢" : "🔴"} ${s.ticker} — ${s.confidence.toFixed(0)}%`, {
            description: `${s.signal} · $${s.price} (${s.change_pct >= 0 ? "+" : ""}${s.change_pct.toFixed(2)}%)`,
          });
        });
      }
    } catch (e) {
      console.error(e);
      toast.error("Failed to load heatmap");
    } finally {
      setLoadingHeatmap(false);
    }
  }, [playAlert]);

  const loadAux = useCallback(async () => {
    try {
      const [s, n, a] = await Promise.all([fetchSentiment(), fetchNews(20), fetchAlerts()]);
      setSentiment(s);
      setNews(n.items || []);
      setAlerts(a);
    } catch (e) {
      console.error(e);
    }
  }, []);

  // Initial + index-change load
  useEffect(() => {
    setLoadingHeatmap(true);
    loadHeatmap(indexId);
  }, [indexId, loadHeatmap]);

  useEffect(() => {
    loadAux();
  }, [loadAux]);

  // Auto-refresh every 15s
  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(() => {
      loadHeatmap(indexId);
      loadAux();
    }, 15000);
    return () => clearInterval(id);
  }, [autoRefresh, indexId, loadHeatmap, loadAux]);

  // Force re-render every second to update "last update" timer
  useEffect(() => {
    const id = setInterval(() => forceTick((x) => x + 1), 1000);
    return () => clearInterval(id);
  }, []);

  const handleCellClick = useCallback((stock) => {
    setDetailTicker(stock.ticker);
    setDetailOpen(true);
  }, []);

  const lastUpdateLabel = useMemo(() => formatTimeAgo(lastUpdate), [lastUpdate]);

  return (
    <div className="App min-h-screen bg-grain text-zinc-100" dir={dir} data-testid="app-root">
      <Toaster
        theme="dark"
        position={dir === "rtl" ? "top-left" : "top-right"}
        toastOptions={{
          style: {
            background: "#141417",
            border: "1px solid #27272a",
            color: "#fff",
            fontFamily: "JetBrains Mono, monospace",
          },
        }}
      />

      <TopBar
        language={language}
        onLanguageToggle={() => setLanguage((l) => (l === "ar" ? "en" : "ar"))}
        soundOn={soundOn}
        onSoundToggle={() => setSoundOn((s) => !s)}
        autoRefresh={autoRefresh}
        onAutoRefreshToggle={setAutoRefresh}
        lastUpdate={lastUpdateLabel}
        t={t}
      />

      <TickerTape stocks={stocks.slice(0, 24)} />

      <main className="w-full max-w-[1920px] mx-auto px-3 sm:px-5 py-4 space-y-4">
        <KPIBar sentiment={sentiment} t={t} />

        <div className="flex flex-col md:flex-row gap-3 md:items-center md:justify-between">
          <IndexTabs value={indexId} onChange={setIndexId} t={t} />
          <FilterBar
            minConfidence={filters.minConfidence}
            onMinConfidence={(v) => setFilters((f) => ({ ...f, minConfidence: v }))}
            signal={filters.signal}
            onSignal={(v) => setFilters((f) => ({ ...f, signal: v }))}
            direction={filters.direction}
            onDirection={(v) => setFilters((f) => ({ ...f, direction: v }))}
            t={t}
          />
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
          <div className="xl:col-span-8">
            <HeatmapGrid
              stocks={stocks}
              loading={loadingHeatmap}
              onCellClick={handleCellClick}
              filters={filters}
            />
          </div>
          <div className="xl:col-span-4 flex flex-col gap-4">
            <RecommendationsPanel
              stocks={stocks}
              onItemClick={(s) => handleCellClick(s)}
              language={language}
              t={t}
            />
            <NewsPanel news={news} t={t} />
          </div>
        </div>

        <MemeAndPumpPanel alerts={alerts} t={t} />

        <footer className="py-6 text-center text-[10px] text-zinc-600 font-mono uppercase tracking-widest">
          Smart Flow · Live Heatmap · Data via Yahoo Finance · {new Date().getFullYear()}
        </footer>
      </main>

      <StockDetailModal
        open={detailOpen}
        ticker={detailTicker}
        indexId={indexId}
        language={language}
        t={t}
        onClose={() => setDetailOpen(false)}
      />
    </div>
  );
}
