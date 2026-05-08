import React from "react";
import { Flame, AlertTriangle, Building2 } from "lucide-react";

function Section({ title, icon, items, accent, renderRow, testid }) {
  return (
    <div className="bg-[#141417] border border-zinc-800 rounded-md p-3 flex-1" data-testid={testid}>
      <div className="flex items-center gap-2 mb-2 pb-2 border-b border-zinc-800">
        {icon}
        <h3 className="text-sm font-semibold text-zinc-100">{title}</h3>
        <span className="text-[10px] font-mono text-zinc-500 ms-auto">{items?.length || 0}</span>
      </div>
      <div className="space-y-1.5 max-h-[260px] overflow-auto">
        {(items || []).length === 0 && (
          <div className="text-xs text-zinc-500 font-mono py-6 text-center">— no signals —</div>
        )}
        {(items || []).map(renderRow)}
      </div>
    </div>
  );
}

export default function MemeAndPumpPanel({ alerts, t }) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4" data-testid="alerts-panel">
      <Section
        testid="meme-section"
        title={t.memeStocks}
        icon={<Flame className="w-4 h-4 text-[#FF9500]" />}
        items={alerts?.meme_stocks}
        renderRow={(s) => (
          <div key={s.ticker} className="flex items-center justify-between p-2 border border-zinc-800 rounded-sm bg-zinc-900/40 hover:bg-zinc-900">
            <div>
              <div className="font-mono font-bold text-sm">{s.ticker}</div>
              <div className="text-[10px] text-zinc-500 font-mono">{s.alert}</div>
            </div>
            <div className="text-end">
              <div
                className="font-mono text-sm font-semibold"
                style={{ color: s.change_pct >= 0 ? "#33ff77" : "#ff6b60" }}
              >
                {s.change_pct >= 0 ? "+" : ""}{s.change_pct.toFixed(2)}%
              </div>
              <div className="text-[10px] text-[#FF9500] font-mono">⚡ {s.strength}</div>
            </div>
          </div>
        )}
      />
      <Section
        testid="pump-section"
        title={t.pumpDump}
        icon={<AlertTriangle className="w-4 h-4 text-[#FF3B30]" />}
        items={alerts?.pump_dump}
        renderRow={(s) => (
          <div key={s.ticker} className="flex items-center justify-between p-2 border border-[#660000] rounded-sm bg-[#330000]/40 hover:bg-[#330000]">
            <div>
              <div className="font-mono font-bold text-sm">{s.ticker}</div>
              <div className="text-[10px] text-[#ff6b60] font-mono">{s.alert}</div>
            </div>
            <div className="text-end">
              <div className="font-mono text-sm font-semibold text-[#33ff77]">+{s.change_pct.toFixed(2)}%</div>
              <div className="text-[10px] text-[#FF3B30] font-mono uppercase">{s.risk}</div>
            </div>
          </div>
        )}
      />
      <Section
        testid="institutional-section"
        title={t.instFlow}
        icon={<Building2 className="w-4 h-4 text-[#3399ff]" />}
        items={alerts?.institutional_flow}
        renderRow={(s) => (
          <div key={s.ticker} className="flex items-center justify-between p-2 border border-zinc-800 rounded-sm bg-zinc-900/40 hover:bg-zinc-900">
            <div>
              <div className="font-mono font-bold text-sm">{s.ticker}</div>
              <div className="text-[10px] text-zinc-500 font-mono">
                ${s.liquidity_musd}M · {s.direction}
              </div>
            </div>
            <div className="text-end">
              <div
                className="font-mono text-sm font-semibold"
                style={{ color: s.change_pct >= 0 ? "#33ff77" : "#ff6b60" }}
              >
                {s.change_pct >= 0 ? "+" : ""}{s.change_pct.toFixed(2)}%
              </div>
              <div className="text-[10px] text-[#3399ff] font-mono">⚡ {s.strength}</div>
            </div>
          </div>
        )}
      />
    </div>
  );
}
