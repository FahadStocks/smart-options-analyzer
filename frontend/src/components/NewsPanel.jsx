import React from "react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Newspaper, ExternalLink } from "lucide-react";

export default function NewsPanel({ news, t }) {
  return (
    <div className="bg-[#141417] border border-zinc-800 rounded-md flex flex-col" data-testid="news-panel">
      <div className="px-4 py-3 border-b border-zinc-800 flex items-center gap-2">
        <Newspaper className="w-4 h-4 text-[#3399ff]" />
        <h3 className="text-sm font-semibold text-zinc-100">{t.news}</h3>
      </div>
      <ScrollArea className="max-h-[420px] flex-1">
        <ul className="divide-y divide-zinc-800">
          {(!news || news.length === 0) && (
            <li className="px-4 py-10 text-center text-zinc-500 text-xs font-mono">Loading news…</li>
          )}
          {news?.slice(0, 12).map((n, i) => (
            <li key={i} className="px-3 py-2.5 hover:bg-zinc-900/50 transition-colors" data-testid={`news-item-${i}`}>
              <a
                href={n.link}
                target="_blank"
                rel="noopener noreferrer"
                className="block group"
              >
                <div className="flex items-start justify-between gap-2 mb-1">
                  <span className="text-[9px] uppercase tracking-widest text-[#FF9500] font-mono">
                    {n.source}
                  </span>
                  <ExternalLink className="w-3 h-3 text-zinc-600 group-hover:text-zinc-300 shrink-0" />
                </div>
                <h4 className="text-xs text-zinc-200 leading-snug group-hover:text-white transition-colors">
                  {n.title}
                </h4>
              </a>
            </li>
          ))}
        </ul>
      </ScrollArea>
    </div>
  );
}
