import React from "react";
import { heatColor, textOnHeat } from "@/lib/colors";
import { TrendingUp, TrendingDown, Activity, Flame } from "lucide-react";

export default function HeatmapCell({ stock, onClick }) {
  const heatType = stock.flow.heat_type;
  const intensity = Math.min(100, Math.max(20, stock.flow.strength));
  const bg = heatColor(heatType, intensity);
  const fg = textOnHeat(heatType, intensity);
  const positive = stock.change_pct >= 0;
  const Icon = positive ? TrendingUp : TrendingDown;
  const unusual = stock.options_summary.unusual_activity;

  return (
    <button
      onClick={() => onClick(stock)}
      className="heat-cell rounded-sm border border-black/30 px-2 py-2 text-start flex flex-col justify-between min-h-[78px]"
      style={{ background: bg, color: fg }}
      data-testid={`heatmap-cell-${stock.ticker}`}
    >
      <div className="flex items-start justify-between gap-1">
        <div className="font-mono font-bold text-sm sm:text-base tracking-tight truncate">
          {stock.ticker}
        </div>
        {unusual && (
          <Flame className="w-3 h-3 shrink-0" style={{ color: fg, opacity: 0.9 }} />
        )}
      </div>
      <div className="flex items-end justify-between gap-1">
        <div className="font-mono text-xs sm:text-sm font-semibold tabular-nums">
          {positive ? "+" : ""}{stock.change_pct.toFixed(2)}%
        </div>
        <div className="flex items-center gap-0.5 opacity-90">
          <Icon className="w-3 h-3" />
          <span className="font-mono text-[10px] tabular-nums">
            {Math.round(stock.flow.strength)}
          </span>
        </div>
      </div>
    </button>
  );
}
