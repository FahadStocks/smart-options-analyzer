import React from "react";
import { TrendingUp, TrendingDown, Gauge, BarChart3 } from "lucide-react";

function FearGreedGauge({ value, label, t }) {
  const pct = Math.max(0, Math.min(100, value));
  const color =
    pct >= 75 ? "#00C853" :
    pct >= 60 ? "#33ff77" :
    pct >= 45 ? "#FF9500" :
    pct >= 25 ? "#cc0000" : "#FF3B30";
  return (
    <div className="flex items-center gap-3" data-testid="fear-greed-gauge">
      <div
        className="relative w-14 h-14 rounded-full flex items-center justify-center"
        style={{
          background: `conic-gradient(${color} ${pct * 3.6}deg, #27272a 0deg)`,
        }}
      >
        <div className="absolute inset-1.5 rounded-full bg-[#141417] flex items-center justify-center">
          <span className="text-sm font-mono font-semibold" style={{ color }}>{value.toFixed(0)}</span>
        </div>
      </div>
      <div>
        <div className="text-[10px] uppercase tracking-widest text-zinc-500">{t.fearGreed}</div>
        <div className="text-xs font-mono font-medium" style={{ color }}>
          {label.replace("_", " ")}
        </div>
      </div>
    </div>
  );
}

function StrengthMeter({ value, label, color = "#00C853", testid }) {
  const pct = Math.max(0, Math.min(100, value));
  return (
    <div className="flex flex-col gap-1.5 min-w-[140px]" data-testid={testid}>
      <div className="flex items-center justify-between">
        <span className="text-[10px] uppercase tracking-widest text-zinc-500">{label}</span>
        <span className="text-sm font-mono font-semibold" style={{ color }}>{pct.toFixed(0)}</span>
      </div>
      <div className="h-2 bg-zinc-800 rounded-sm overflow-hidden">
        <div className="h-full transition-all duration-500" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  );
}

export default function KPIBar({ sentiment, t }) {
  if (!sentiment) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-3 p-4 border border-zinc-800 bg-[#141417] rounded-md" data-testid="kpi-bar-loading">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="h-14 shimmer rounded-sm" />
        ))}
      </div>
    );
  }

  return (
    <div
      className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4 p-4 border border-zinc-800 bg-[#141417] rounded-md"
      data-testid="kpi-bar"
    >
      <FearGreedGauge value={sentiment.fear_greed} label={sentiment.fear_greed_label} t={t} />
      <StrengthMeter
        value={sentiment.market_strength}
        label={t.marketStrength}
        color="#33ff77"
        testid="market-strength"
      />
      <StrengthMeter
        value={sentiment.nasdaq_strength}
        label={t.nasdaqStrength}
        color="#3399ff"
        testid="nasdaq-strength"
      />
      <div className="flex flex-col gap-1.5">
        <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-widest text-zinc-500">
          <TrendingUp className="w-3 h-3 text-[#00C853]" />
          {t.topGainers}
        </div>
        <div className="flex flex-wrap gap-1.5" data-testid="top-gainers">
          {sentiment.top_gainers?.slice(0, 3).map((g) => (
            <div key={g.ticker} className="px-2 py-0.5 bg-[#004d20] text-[#33ff77] text-[10px] font-mono font-semibold rounded-sm border border-[#007a33]">
              {g.ticker} <span className="text-white/80">+{g.change_pct.toFixed(2)}%</span>
            </div>
          ))}
        </div>
      </div>
      <div className="flex flex-col gap-1.5">
        <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-widest text-zinc-500">
          <TrendingDown className="w-3 h-3 text-[#FF3B30]" />
          {t.topLosers}
        </div>
        <div className="flex flex-wrap gap-1.5" data-testid="top-losers">
          {sentiment.top_losers?.slice(0, 3).map((g) => (
            <div key={g.ticker} className="px-2 py-0.5 bg-[#660000] text-[#ff6b60] text-[10px] font-mono font-semibold rounded-sm border border-[#990000]">
              {g.ticker} <span className="text-white/80">{g.change_pct.toFixed(2)}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
