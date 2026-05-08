import { useEffect, useRef, useState } from "react";

export default function useAutoRefresh(fn, intervalMs = 15000, enabled = true) {
  const [tick, setTick] = useState(0);
  const ref = useRef(null);
  useEffect(() => {
    if (!enabled) return undefined;
    ref.current = setInterval(() => {
      setTick((t) => t + 1);
      fn();
    }, intervalMs);
    return () => {
      if (ref.current) clearInterval(ref.current);
    };
  }, [fn, intervalMs, enabled]);
  return tick;
}
