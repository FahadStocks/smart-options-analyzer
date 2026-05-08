import React from "react";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Volume2, VolumeX, Languages, Send, Activity, Zap } from "lucide-react";

export default function TopBar({
  language,
  onLanguageToggle,
  soundOn,
  onSoundToggle,
  autoRefresh,
  onAutoRefreshToggle,
  lastUpdate,
  t,
}) {
  return (
    <header
      className="sticky top-0 z-40 bg-[#09090b]/95 backdrop-blur border-b border-zinc-800"
      data-testid="top-bar"
    >
      <div className="w-full max-w-[1920px] mx-auto px-3 sm:px-5 py-3 flex items-center gap-3">
        {/* Logo / brand */}
        <div className="flex items-center gap-3 min-w-0">
          <div className="relative">
            <div className="w-9 h-9 rounded-md bg-gradient-to-br from-[#00C853] to-[#007AFF] flex items-center justify-center">
              <Zap className="w-5 h-5 text-black" strokeWidth={2.5} />
            </div>
            <span className="absolute -top-1 -right-1 live-dot" />
          </div>
          <div className="min-w-0">
            <h1 className="text-base sm:text-lg font-semibold tracking-tight truncate" data-testid="app-title">
              {t.appTitle}
            </h1>
            <p className="text-[10px] sm:text-xs text-zinc-500 truncate font-mono">
              {t.appSub}
            </p>
          </div>
        </div>

        <div className="flex-1" />

        {/* Live status pill */}
        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-sm border border-zinc-800 bg-zinc-900/60">
          <Activity className="w-3.5 h-3.5 text-[#00C853]" />
          <span className="text-[10px] uppercase tracking-widest text-zinc-300 font-mono">
            {t.live}
          </span>
          <span className="text-[10px] text-zinc-500 font-mono" data-testid="last-update">
            {lastUpdate}
          </span>
        </div>

        {/* Auto refresh */}
        <div className="hidden sm:flex items-center gap-2 px-2 py-1.5 rounded-sm">
          <span className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">{t.autoRefresh}</span>
          <Switch
            checked={autoRefresh}
            onCheckedChange={onAutoRefreshToggle}
            data-testid="auto-refresh-toggle"
          />
        </div>

        {/* Sound toggle */}
        <Button
          variant="ghost"
          size="icon"
          className="text-zinc-300 hover:text-white"
          onClick={onSoundToggle}
          aria-label="sound"
          data-testid="sound-toggle"
        >
          {soundOn ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
        </Button>

        {/* Language */}
        <Button
          variant="outline"
          size="sm"
          className="border-zinc-700 text-zinc-200 hover:bg-zinc-800 font-mono"
          onClick={onLanguageToggle}
          data-testid="language-toggle"
        >
          <Languages className="w-3.5 h-3.5 me-1" />
          {language === "ar" ? "EN" : "AR"}
        </Button>
      </div>
    </header>
  );
}
