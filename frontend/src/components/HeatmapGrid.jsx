import React, { useMemo } from "react";
import HeatmapCell from "./HeatmapCell";

export default function HeatmapGrid({ stocks, loading, onCellClick, filters }) {
  const filtered = useMemo(() => {
    if (!stocks) return [];
    let arr = stocks;
    if (filters.signal && filters.signal !== "ALL") {
      arr = arr.filter((s) => s.signal === filters.signal);
    }
    if (filters.direction === "LONG") {
      arr = arr.filter((s) => s.change_pct > 0);
    } else if (filters.direction === "SHORT") {
      arr = arr.filter((s) => s.change_pct < 0);
    }
    if (filters.minConfidence > 0) {
      arr = arr.filter((s) => s.confidence >= filters.minConfidence);
    }
    // Sort by strength desc to put hottest names first
    return [...arr].sort((a, b) => (b.flow?.strength ?? 0) - (a.flow?.strength ?? 0));
  }, [stocks, filters]);

  if (loading && (!stocks || stocks.length === 0)) {
    return (
      <div className="grid grid-cols-3 sm:grid-cols-5 md:grid-cols-6 lg:grid-cols-7 xl:grid-cols-8 gap-1.5 p-3 border border-zinc-800 bg-[#141417] rounded-md min-h-[400px]" data-testid="heatmap-loading">
        {[...Array(40)].map((_, i) => (
          <div key={i} className="h-[78px] shimmer rounded-sm" />
        ))}
      </div>
    );
  }

  return (
    <div
      className="border border-zinc-800 bg-[#141417] rounded-md p-3"
      data-testid="heatmap-grid"
    >
      <div className="grid grid-cols-3 sm:grid-cols-5 md:grid-cols-6 lg:grid-cols-7 xl:grid-cols-8 gap-1.5">
        {filtered.map((s) => (
          <HeatmapCell key={s.ticker} stock={s} onClick={onCellClick} />
        ))}
        {filtered.length === 0 && (
          <div className="col-span-full py-12 text-center text-zinc-500 font-mono text-sm">
            No stocks match current filters.
          </div>
        )}
      </div>
    </div>
  );
}
