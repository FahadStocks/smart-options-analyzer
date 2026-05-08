import React from "react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { Send, ChevronRight } from "lucide-react";
import { SIGNAL_BORDER, SIGNAL_COLOR, SIGNAL_LABEL } from "@/lib/colors";

export default function RecommendationsPanel({ stocks, onItemClick, language, t }) {
  const recs = (stocks || [])
    .filter((s) => s.confidence >= 80 && (s.signal === "STRONG_CALL" || s.signal === "STRONG_PUT"))
    .sort((a, b) => b.confidence - a.confidence)
    .slice(0, 12);

  return (
    <div className="bg-[#141417] border border-zinc-800 rounded-md flex flex-col" data-testid="recommendations-panel">
      <div className="px-4 py-3 border-b border-zinc-800 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-zinc-100">{t.recommendations}</h3>
        <span className="text-[10px] font-mono text-zinc-500">{recs.length} signals</span>
      </div>
      <ScrollArea className="max-h-[460px] flex-1">
        <ul className="divide-y divide-zinc-800">
          {recs.length === 0 && (
            <li className="px-4 py-10 text-center text-zinc-500 text-xs font-mono">
              No high-conviction setups right now.
            </li>
          )}
          {recs.map((s) => (
            <li
              key={s.ticker}
              className={`px-3 py-2.5 hover:bg-zinc-900/60 cursor-pointer transition-colors ${SIGNAL_BORDER[s.signal]}`}
              onClick={() => onItemClick(s)}
              data-testid={`rec-row-${s.ticker}`}
            >
              <div className="flex items-center gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-bold text-sm">{s.ticker}</span>
                    <span
                      className="text-[9px] font-mono font-semibold px-1.5 py-0.5 rounded-sm"
                      style={{ background: SIGNAL_COLOR[s.signal] + "22", color: SIGNAL_COLOR[s.signal] }}
                    >
                      {SIGNAL_LABEL[s.signal]?.[language]}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 mt-0.5">
                    <span className="text-[11px] font-mono text-zinc-400">
                      ${s.price.toFixed(2)}
                    </span>
                    <span
                      className="text-[11px] font-mono"
                      style={{ color: s.change_pct >= 0 ? "#33ff77" : "#ff6b60" }}
                    >
                      {s.change_pct >= 0 ? "+" : ""}{s.change_pct.toFixed(2)}%
                    </span>
                  </div>
                </div>
                <div className="flex flex-col items-end">
                  <span
                    className="text-base font-mono font-bold"
                    style={{ color: SIGNAL_COLOR[s.signal] }}
                  >
                    {s.confidence.toFixed(0)}%
                  </span>
                  <ChevronRight className="w-3 h-3 text-zinc-600" />
                </div>
              </div>
            </li>
          ))}
        </ul>
      </ScrollArea>
    </div>
  );
}
