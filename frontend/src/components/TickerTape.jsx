import React from "react";

export default function TickerTape({ stocks }) {
  if (!stocks || stocks.length === 0) return null;
  // Duplicate list for seamless loop
  const items = [...stocks, ...stocks];
  return (
    <div className="overflow-hidden border-y border-zinc-800 bg-[#0c0c0e]" data-testid="ticker-tape">
      <div className="ticker-tape animate-ticker py-2 px-4">
        {items.map((s, i) => (
          <span key={`${s.ticker}-${i}`} className="inline-flex items-center gap-2 font-mono text-xs">
            <span className="font-semibold text-zinc-200">{s.ticker}</span>
            <span className="text-zinc-400">${s.price.toFixed(2)}</span>
            <span style={{ color: s.change_pct >= 0 ? "#33ff77" : "#ff6b60" }}>
              {s.change_pct >= 0 ? "+" : ""}{s.change_pct.toFixed(2)}%
            </span>
            <span className="text-zinc-700 mx-2">·</span>
          </span>
        ))}
      </div>
    </div>
  );
}
