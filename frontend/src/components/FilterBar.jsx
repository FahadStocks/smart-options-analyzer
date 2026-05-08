import React from "react";
import { Slider } from "@/components/ui/slider";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { Filter } from "lucide-react";

export default function FilterBar({
  minConfidence, onMinConfidence,
  signal, onSignal,
  direction, onDirection,
  t,
}) {
  return (
    <div
      className="flex flex-col lg:flex-row gap-4 p-4 border border-zinc-800 bg-[#141417] rounded-md"
      data-testid="filter-bar"
    >
      <div className="flex items-center gap-2 text-zinc-300 min-w-fit">
        <Filter className="w-4 h-4 text-zinc-500" />
        <span className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">{t.filters}</span>
      </div>

      <div className="flex flex-col gap-1 min-w-[200px] flex-1">
        <div className="flex justify-between text-[10px] uppercase tracking-widest text-zinc-500">
          <span>{t.minConfidence}</span>
          <span className="font-mono text-zinc-200">{minConfidence}%</span>
        </div>
        <Slider
          value={[minConfidence]}
          onValueChange={(v) => onMinConfidence(v[0])}
          min={0}
          max={100}
          step={5}
          data-testid="confidence-slider"
        />
      </div>

      <div className="flex gap-2 flex-wrap">
        <div className="min-w-[140px]">
          <span className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">{t.classification}</span>
          <Select value={signal} onValueChange={onSignal}>
            <SelectTrigger className="bg-zinc-900 border-zinc-700 text-zinc-100 font-mono text-xs" data-testid="signal-filter">
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="bg-zinc-900 border-zinc-700 text-zinc-100">
              <SelectItem value="ALL">{t.all}</SelectItem>
              <SelectItem value="STRONG_CALL">{t.callOnly}</SelectItem>
              <SelectItem value="STRONG_PUT">{t.putOnly}</SelectItem>
              <SelectItem value="WATCHLIST">{t.watchlist}</SelectItem>
              <SelectItem value="NEUTRAL">{t.neutral}</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="min-w-[140px]">
          <span className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">{t.direction}</span>
          <Select value={direction} onValueChange={onDirection}>
            <SelectTrigger className="bg-zinc-900 border-zinc-700 text-zinc-100 font-mono text-xs" data-testid="direction-filter">
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="bg-zinc-900 border-zinc-700 text-zinc-100">
              <SelectItem value="ALL">{t.all}</SelectItem>
              <SelectItem value="LONG">{t.longOnly}</SelectItem>
              <SelectItem value="SHORT">{t.shortOnly}</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  );
}
