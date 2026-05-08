// Heat color resolver – maps heat_type + intensity (0..100) -> Tailwind bg color
export const HEAT_SCALE = {
  BUY_FLOW: ["#004d20", "#007a33", "#00a846", "#00c853", "#33ff77"],
  SELL_FLOW: ["#660000", "#990000", "#cc0000", "#ff3b30", "#ff6b60"],
  VOLATILITY: ["#663a00", "#995700", "#cc7400", "#ff9500", "#ffad33"],
  LIQUIDITY: ["#003366", "#004c99", "#0066cc", "#007aff", "#3399ff"],
};

export function heatColor(heatType, intensity = 50) {
  const scale = HEAT_SCALE[heatType] || HEAT_SCALE.LIQUIDITY;
  const idx = Math.min(scale.length - 1, Math.max(0, Math.floor((intensity / 100) * scale.length)));
  return scale[idx];
}

export function textOnHeat(heatType, intensity = 50) {
  // Lightest cells need black text; darker ones need white
  const i = intensity / 100;
  if (heatType === "BUY_FLOW" && i > 0.78) return "#000000";
  if (heatType === "VOLATILITY" && i > 0.6) return "#000000";
  return "#ffffff";
}

export const SIGNAL_COLOR = {
  STRONG_CALL: "#00C853",
  STRONG_PUT: "#FF3B30",
  WATCHLIST: "#FF9500",
  NEUTRAL: "#71717a",
};

export const SIGNAL_BORDER = {
  STRONG_CALL: "border-l-4 border-[#00C853]",
  STRONG_PUT: "border-l-4 border-[#FF3B30]",
  WATCHLIST: "border-l-4 border-[#FF9500]",
  NEUTRAL: "border-l-4 border-zinc-600",
};

export const SIGNAL_LABEL = {
  STRONG_CALL: { ar: "🟢 Strong CALL", en: "🟢 Strong CALL" },
  STRONG_PUT: { ar: "🔴 Strong PUT", en: "🔴 Strong PUT" },
  WATCHLIST: { ar: "🟠 مراقبة", en: "🟠 Watchlist" },
  NEUTRAL: { ar: "⚪ محايد", en: "⚪ Neutral" },
};
