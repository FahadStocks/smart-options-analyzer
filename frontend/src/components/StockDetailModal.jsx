import React, { useEffect, useState } from "react";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Loader2, Send, Brain, Target, ShieldAlert, Newspaper, Activity, Building2, Zap } from "lucide-react";
import { SIGNAL_COLOR, SIGNAL_LABEL } from "@/lib/colors";
import { analyzeStock, sendTelegram } from "@/lib/api";
import { toast } from "sonner";

function MetricRow({ label, value, color, mono = true }) {
  return (
    <div className="flex justify-between items-center py-1 border-b border-zinc-800 last:border-0">
      <span className="text-[10px] uppercase tracking-widest text-zinc-500">{label}</span>
      <span className={`text-sm font-semibold ${mono ? "font-mono" : ""}`} style={color ? { color } : {}}>
        {value}
      </span>
    </div>
  );
}

function ConfidenceRing({ value, label, color }) {
  const pct = Math.max(0, Math.min(100, value));
  return (
    <div className="flex flex-col items-center">
      <div
        className="relative w-24 h-24 rounded-full flex items-center justify-center"
        style={{ background: `conic-gradient(${color} ${pct * 3.6}deg, #27272a 0deg)` }}
      >
        <div className="absolute inset-2 rounded-full bg-[#141417] flex flex-col items-center justify-center">
          <span className="text-xl font-mono font-bold" style={{ color }}>{pct.toFixed(0)}%</span>
          <span className="text-[9px] uppercase tracking-widest text-zinc-500">{label}</span>
        </div>
      </div>
    </div>
  );
}

export default function StockDetailModal({ open, ticker, indexId, language, t, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    if (open && ticker) {
      setLoading(true);
      setData(null);
      analyzeStock(ticker, language)
        .then((d) => { if (!cancelled) setData(d); })
        .catch((e) => { console.error(e); toast.error("Failed to analyze"); })
        .finally(() => { if (!cancelled) setLoading(false); });
    }
    return () => { cancelled = true; };
  }, [open, ticker, language]);

  const handleSend = async () => {
    if (!ticker) return;
    setSending(true);
    try {
      const res = await sendTelegram(ticker, indexId, language);
      if (res.sent) {
        toast.success(t.sentSuccess);
      } else {
        const reason = res.details?.reason || "";
        if (reason.toLowerCase().includes("not configured")) {
          toast.error(t.telegramNotConfigured);
        } else {
          toast.error(`${t.sentFail}: ${reason}`);
        }
      }
    } catch (e) {
      toast.error(t.sentFail);
    } finally {
      setSending(false);
    }
  };

  const ai = data?.ai;
  const quote = data?.quote;
  const flow = data?.flow;
  const options = data?.options;
  const classifier = data?.classifier;
  const verdict = ai?.verdict || classifier?.signal || "NEUTRAL";
  const verdictColor = SIGNAL_COLOR[verdict];

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent
        className="max-w-5xl max-h-[92vh] overflow-y-auto bg-[#0c0c0e] border-zinc-800 text-zinc-100"
        data-testid="stock-detail-modal"
      >
        <DialogHeader>
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div
                className="w-12 h-12 rounded-md flex items-center justify-center font-mono font-bold text-lg"
                style={{ background: verdictColor + "22", color: verdictColor }}
              >
                {ticker}
              </div>
              <div className="min-w-0">
                <DialogTitle className="text-xl font-mono">
                  {ticker}
                  {quote && (
                    <span className="ms-3 text-base font-mono" style={{ color: quote.change_pct >= 0 ? "#00C853" : "#FF3B30" }}>
                      ${quote.price.toFixed(2)} {quote.change_pct >= 0 ? "+" : ""}{quote.change_pct.toFixed(2)}%
                    </span>
                  )}
                </DialogTitle>
                <DialogDescription className="text-xs font-mono text-zinc-500">
                  {SIGNAL_LABEL[verdict]?.[language]} · {t.confidence}: {ai?.confidence?.toFixed(0) ?? "—"}%
                </DialogDescription>
              </div>
            </div>
            <Button
              onClick={handleSend}
              disabled={sending || loading || !data}
              className="bg-[#00C853] hover:bg-[#00a846] text-black font-mono font-semibold"
              data-testid="send-telegram-btn"
            >
              {sending ? <Loader2 className="w-4 h-4 animate-spin me-2" /> : <Send className="w-4 h-4 me-2" />}
              {t.sendTelegram}
            </Button>
          </div>
        </DialogHeader>

        {loading && (
          <div className="flex flex-col items-center py-12 gap-3">
            <Loader2 className="w-10 h-10 animate-spin text-[#00C853]" />
            <p className="text-sm text-zinc-400 font-mono">{t.aiThinking}</p>
          </div>
        )}

        {data && (
          <Tabs defaultValue="ai" className="w-full">
            <TabsList className="bg-zinc-900 border border-zinc-800">
              <TabsTrigger value="ai" data-testid="tab-ai" className="font-mono text-xs">
                <Brain className="w-3 h-3 me-1" />{t.aiAnalysis}
              </TabsTrigger>
              <TabsTrigger value="options" data-testid="tab-options" className="font-mono text-xs">
                <Activity className="w-3 h-3 me-1" />{t.optionsFlow}
              </TabsTrigger>
              <TabsTrigger value="targets" data-testid="tab-targets" className="font-mono text-xs">
                <Target className="w-3 h-3 me-1" />{t.targets}
              </TabsTrigger>
            </TabsList>

            <TabsContent value="ai" className="mt-4">
              <div className="grid md:grid-cols-3 gap-4">
                <div className="md:col-span-1 flex flex-col items-center gap-4 bg-[#141417] border border-zinc-800 rounded-md p-4">
                  <ConfidenceRing
                    value={ai?.confidence ?? 0}
                    label={t.confidence}
                    color={verdictColor}
                  />
                  <div
                    className="px-3 py-1 rounded-sm font-mono font-semibold text-xs"
                    style={{ background: verdictColor + "22", color: verdictColor }}
                  >
                    {SIGNAL_LABEL[verdict]?.[language]}
                  </div>
                  <div className="w-full space-y-1">
                    <MetricRow label={t.trend} value={ai?.trend_direction} color={verdictColor} />
                    <MetricRow label={t.optPressure} value={ai?.options_pressure} />
                    <MetricRow label={t.newsSentiment} value={ai?.news_sentiment} />
                    <MetricRow label={t.instAccum} value={ai?.institutional_accumulation ? t.yes : t.no} color={ai?.institutional_accumulation ? "#00C853" : undefined} />
                  </div>
                </div>

                <div className="md:col-span-2 space-y-3">
                  <Section icon={<Brain className="w-4 h-4 text-[#00C853]" />} title={t.entry}>
                    {ai?.entry_reason}
                  </Section>
                  <div className="grid sm:grid-cols-2 gap-3">
                    <Section icon={<Activity className="w-4 h-4 text-[#3399ff]" />} title={t.liquidity}>
                      {ai?.liquidity_analysis}
                    </Section>
                    <Section icon={<Building2 className="w-4 h-4 text-[#FF9500]" />} title={t.buyersSellers}>
                      {ai?.buyers_vs_sellers}
                    </Section>
                  </div>
                  <Section icon={<Zap className="w-4 h-4 text-[#FF3B30]" />} title={t.outlook}>
                    {ai?.next_move_outlook}
                  </Section>
                  {data.news_headline && (
                    <Section icon={<Newspaper className="w-4 h-4 text-zinc-400" />} title="News">
                      {data.news_headline}
                    </Section>
                  )}
                </div>
              </div>
            </TabsContent>

            <TabsContent value="options" className="mt-4">
              <div className="grid md:grid-cols-4 gap-3 mb-4">
                <Stat label={t.pcr} value={options.put_call_ratio.toFixed(2)} color={options.put_call_ratio > 1 ? "#FF3B30" : "#00C853"} />
                <Stat label={t.iv} value={`${options.implied_volatility.toFixed(1)}%`} color="#FF9500" />
                <Stat label={t.gamma} value={options.gamma.toFixed(3)} color="#3399ff" />
                <Stat label={t.delta} value={options.delta.toFixed(2)} color={options.delta > 0 ? "#00C853" : "#FF3B30"} />
              </div>
              <div className="border border-zinc-800 rounded-md overflow-hidden" data-testid="options-chain">
                <table className="w-full text-xs font-mono">
                  <thead className="bg-zinc-900 text-zinc-400">
                    <tr>
                      <th className="text-start p-2">{t.strike}</th>
                      <th className="text-end p-2">{t.callVol}</th>
                      <th className="text-end p-2">{t.putVol}</th>
                      <th className="text-end p-2">{t.oi}</th>
                      <th className="text-end p-2">{t.iv}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {options.chain.map((row) => (
                      <tr key={row.strike} className="border-t border-zinc-800 hover:bg-zinc-900/50">
                        <td className="p-2 text-zinc-200 font-semibold">${row.strike.toFixed(1)}</td>
                        <td className="p-2 text-end" style={{ color: "#33ff77" }}>{row.call_volume.toLocaleString()}</td>
                        <td className="p-2 text-end" style={{ color: "#ff6b60" }}>{row.put_volume.toLocaleString()}</td>
                        <td className="p-2 text-end text-zinc-300">{row.open_interest.toLocaleString()}</td>
                        <td className="p-2 text-end text-zinc-400">{row.iv.toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <Pill label={`${t.expiry}: ${options.expiry}`} />
                <Pill label={`Most Active: $${options.most_active_strike}`} color="#3399ff" />
                {options.unusual_activity && <Pill label={`🔥 ${t.unusualOpts}`} color="#FF9500" />}
              </div>
            </TabsContent>

            <TabsContent value="targets" className="mt-4">
              <div className="grid md:grid-cols-2 gap-4">
                <div className="bg-[#141417] border border-zinc-800 rounded-md p-4 space-y-2" data-testid="target-list">
                  <h3 className="text-xs uppercase tracking-widest text-zinc-500 mb-2">{t.targets}</h3>
                  {classifier.targets.map((tgt, i) => (
                    <div key={i} className="flex justify-between p-2 border border-zinc-800 rounded-sm hover:bg-zinc-900/50">
                      <span className="text-zinc-400 font-mono text-xs">T{i + 1}</span>
                      <span className="font-mono font-semibold" style={{ color: "#00C853" }}>${tgt}</span>
                    </div>
                  ))}
                </div>
                <div className="bg-[#141417] border border-zinc-800 rounded-md p-4">
                  <h3 className="text-xs uppercase tracking-widest text-zinc-500 mb-2 flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-[#FF3B30]" />
                    {t.stop}
                  </h3>
                  <div className="font-mono font-bold text-2xl" style={{ color: "#FF3B30" }}>
                    ${classifier.stop_loss}
                  </div>
                  <div className="mt-4 space-y-1.5">
                    <MetricRow label="EMA21" value={`$${quote.ema21}`} />
                    <MetricRow label="EMA50" value={`$${quote.ema50}`} />
                    <MetricRow label="VWAP" value={`$${quote.vwap}`} />
                    <MetricRow label="RSI" value={quote.rsi.toFixed(1)} color={quote.rsi > 70 ? "#FF3B30" : quote.rsi < 30 ? "#00C853" : undefined} />
                  </div>
                </div>
              </div>
            </TabsContent>
          </Tabs>
        )}
      </DialogContent>
    </Dialog>
  );
}

function Section({ icon, title, children }) {
  return (
    <div className="bg-[#141417] border border-zinc-800 rounded-md p-3">
      <div className="flex items-center gap-2 mb-1.5">
        {icon}
        <h4 className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">{title}</h4>
      </div>
      <p className="text-sm text-zinc-200 leading-relaxed">{children}</p>
    </div>
  );
}

function Stat({ label, value, color = "#ffffff" }) {
  return (
    <div className="bg-[#141417] border border-zinc-800 rounded-md p-3">
      <div className="text-[10px] uppercase tracking-widest text-zinc-500">{label}</div>
      <div className="text-xl font-mono font-bold" style={{ color }}>{value}</div>
    </div>
  );
}

function Pill({ label, color }) {
  return (
    <span
      className="px-2.5 py-1 text-[10px] font-mono font-semibold uppercase tracking-widest rounded-sm border"
      style={color ? { color, borderColor: color + "55", background: color + "11" } : { color: "#a1a1aa", borderColor: "#3f3f46", background: "#18181b" }}
    >
      {label}
    </span>
  );
}
