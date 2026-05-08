import React from "react";

export default function IndexTabs({ value, onChange, t }) {
  const tabs = [
    { id: "DOW", label: t.indices.DOW },
    { id: "NASDAQ", label: t.indices.NASDAQ },
    { id: "SP500", label: t.indices.SP500 },
  ];
  return (
    <div className="flex gap-1 p-1 bg-[#141417] border border-zinc-800 rounded-md w-full sm:w-fit" data-testid="index-tabs">
      {tabs.map((tab) => {
        const active = value === tab.id;
        return (
          <button
            key={tab.id}
            onClick={() => onChange(tab.id)}
            data-active={active}
            data-testid={`tab-${tab.id.toLowerCase()}`}
            className={
              "flex-1 sm:flex-none px-4 py-2 text-xs sm:text-sm font-medium rounded-sm transition-all " +
              (active
                ? "bg-zinc-100 text-black shadow-sm"
                : "text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800")
            }
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}
