"use client";

import { Bot, User, Send } from "lucide-react";

type WidgetPreviewProps = {
  botName: string;
  themeMode: "LIGHT" | "DARK";
  primaryHex: string;
  secondaryHex: string;
};

export function WidgetPreview({ botName, themeMode, primaryHex, secondaryHex }: WidgetPreviewProps) {
  const isDark = themeMode === "DARK";
  return (
    <div
      className="rounded-lg border overflow-hidden flex flex-col h-[400px] w-full max-w-sm mx-auto"
      style={{
        backgroundColor: isDark ? secondaryHex : "#f5f5f5",
        color: isDark ? "#ededed" : "#171717",
      }}
    >
      <div className="px-3 py-2 flex items-center justify-between shrink-0" style={{ backgroundColor: primaryHex, color: "#1a1a1a" }}>
        <span className="text-sm font-medium truncate">{botName} // Online</span>
        <button type="button" className="opacity-70 hover:opacity-100" aria-label="Close">
          ×
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        <div className="flex gap-2">
          <div className="shrink-0 h-6 w-6 rounded-full flex items-center justify-center" style={{ backgroundColor: primaryHex + "40" }}>
            <Bot className="h-3 w-3" style={{ color: primaryHex }} />
          </div>
          <div className="rounded-lg px-3 py-2 text-sm max-w-[85%]" style={{ backgroundColor: isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.06)" }}>
            Hello! I'm your Neural Assistant. How can I help you optimize your technical marketing data today?
          </div>
        </div>
        <div className="flex gap-2 justify-end">
          <div className="rounded-lg px-3 py-2 text-sm max-w-[85%] text-white" style={{ backgroundColor: primaryHex }}>
            Show me the latest attribution insights for Sector 7.
          </div>
          <div className="shrink-0 h-6 w-6 rounded-full flex items-center justify-center" style={{ backgroundColor: isDark ? "rgba(255,255,255,0.2)" : "rgba(0,0,0,0.08)" }}>
            <User className="h-3 w-3" />
          </div>
        </div>
      </div>
      <div className="p-2 flex gap-2 shrink-0 border-t" style={{ borderColor: isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.08)" }}>
        <input
          type="text"
          placeholder="Type a message..."
          className="flex-1 rounded-md px-3 py-2 text-sm bg-transparent border outline-none"
          style={{ borderColor: isDark ? "rgba(255,255,255,0.2)" : "rgba(0,0,0,0.15)" }}
          readOnly
        />
        <button type="button" className="rounded-md p-2 flex items-center justify-center" style={{ backgroundColor: primaryHex, color: "#1a1a1a" }}>
          <Send className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
