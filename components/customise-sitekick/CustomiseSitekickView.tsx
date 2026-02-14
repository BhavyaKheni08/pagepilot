"use client";

import { useState } from "react";
import Link from "next/link";
import { X, Sun, Moon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { WidgetPreview } from "./WidgetPreview";

const QUICK_PRESETS = [
  { name: "teal", hex: "#4ECDC4" },
  { name: "purple", hex: "#A855F7" },
  { name: "green", hex: "#22C55E" },
  { name: "white", hex: "#E2E8F0" },
];

type CustomiseSitekickViewProps = { sitekickId: string };

export function CustomiseSitekickView({ sitekickId }: CustomiseSitekickViewProps) {
  const [botName, setBotName] = useState("Neural Assistant v1.4");
  const [themeMode, setThemeMode] = useState<"LIGHT" | "DARK">("LIGHT");
  const [primaryHex, setPrimaryHex] = useState("#4ECDC4");
  const [secondaryHex, setSecondaryHex] = useState("#2D2D31");
  const [coreDirective, setCoreDirective] = useState(
    "You are a specialized technical marketing assistant. Deliver high-precision data insights while maintaining a professional, analytical tone."
  );
  const [creativityIndex, setCreativityIndex] = useState(0.4);

  return (
    <div className="flex flex-col lg:flex-row min-h-[calc(100vh-3.5rem)]">
      <div className="lg:w-1/2 border-r border-border p-6 flex flex-col items-center justify-start">
        <p className="text-xs text-muted-foreground mb-2 w-full">LIVE_PREVIEW_ACTIVE</p>
        <WidgetPreview
          botName={botName}
          themeMode={themeMode}
          primaryHex={primaryHex}
          secondaryHex={secondaryHex}
        />
        <p className="text-xs text-muted-foreground mt-4">VIEWPORT: DESKTOP_1440PX</p>
      </div>
      <div className="lg:w-1/2 p-6 overflow-y-auto">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Customise Sitekick</h1>
            <p className="text-sm text-muted-foreground">SYSTEM.NEURAL_MANAGER V2.5.0</p>
          </div>
          <Button variant="ghost" size="icon" asChild>
            <Link href={`/dashboard/${sitekickId}`}>
              <X className="h-4 w-4" />
            </Link>
          </Button>
        </div>
        <div className="space-y-6">
          <div>
            <Label className="text-xs uppercase tracking-wider text-muted-foreground">
              01 Identity Configuration
            </Label>
            <Label className="block mt-2 text-sm">BOT NAME</Label>
            <Input
              value={botName}
              onChange={(e) => setBotName(e.target.value)}
              className="mt-1"
            />
          </div>
          <div>
            <Label className="text-xs uppercase tracking-wider text-muted-foreground">
              02 Visual Accent
            </Label>
            <div className="mt-2 space-y-3">
              <div>
                <Label className="text-sm">THEME MODE</Label>
                <div className="flex gap-2 mt-1">
                  <Button
                    type="button"
                    variant={themeMode === "LIGHT" ? "default" : "outline"}
                    size="sm"
                    className="gap-1.5"
                    onClick={() => setThemeMode("LIGHT")}
                  >
                    <Sun className="h-4 w-4" /> LIGHT
                  </Button>
                  <Button
                    type="button"
                    variant={themeMode === "DARK" ? "default" : "outline"}
                    size="sm"
                    className="gap-1.5"
                    onClick={() => setThemeMode("DARK")}
                  >
                    <Moon className="h-4 w-4" /> DARK
                  </Button>
                </div>
              </div>
              <div>
                <Label className="text-sm">QUICK_PRESETS</Label>
                <div className="flex gap-2 mt-1">
                  {QUICK_PRESETS.map((p) => (
                    <button
                      key={p.name}
                      type="button"
                      className="h-8 w-8 rounded-md border-2 border-border hover:border-primary transition-colors"
                      style={{ backgroundColor: p.hex }}
                      onClick={() => setPrimaryHex(p.hex)}
                      aria-label={p.name}
                    />
                  ))}
                </div>
              </div>
              <div className="flex gap-2 items-center">
                <div className="flex-1">
                  <Label className="text-sm">PRIMARY_HEX</Label>
                  <div className="flex gap-2 mt-1">
                    <Input
                      value={primaryHex}
                      onChange={(e) => setPrimaryHex(e.target.value)}
                      className="font-mono"
                    />
                    <div
                      className="h-9 w-9 rounded-md border shrink-0"
                      style={{ backgroundColor: primaryHex }}
                    />
                  </div>
                </div>
                <div className="flex-1">
                  <Label className="text-sm">SECONDARY_HEX</Label>
                  <div className="flex gap-2 mt-1">
                    <Input
                      value={secondaryHex}
                      onChange={(e) => setSecondaryHex(e.target.value)}
                      className="font-mono"
                    />
                    <div
                      className="h-9 w-9 rounded-md border shrink-0"
                      style={{ backgroundColor: secondaryHex }}
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div>
            <Label className="text-xs uppercase tracking-wider text-muted-foreground">
              03 Cognitive Matrix
            </Label>
            <div className="mt-2 space-y-3">
              <div>
                <div className="flex justify-between items-center">
                  <Label className="text-sm">CORE DIRECTIVE</Label>
                  <span className="text-xs text-muted-foreground">CHAR: {coreDirective.length}</span>
                </div>
                <Textarea
                  value={coreDirective}
                  onChange={(e) => setCoreDirective(e.target.value)}
                  className="mt-1 min-h-[100px]"
                />
              </div>
              <div>
                <Label className="text-sm">CREATIVITY_INDEX: {creativityIndex.toFixed(2)}</Label>
                <Slider
                  value={[creativityIndex]}
                  onValueChange={([v]) => setCreativityIndex(v)}
                  max={1}
                  step={0.01}
                  className="mt-2"
                />
                <div className="flex justify-between text-xs text-muted-foreground mt-1">
                  <span>PRECISE</span>
                  <span>OPTIMAL</span>
                  <span>EXPANSIVE</span>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-8">
          <Button variant="outline" asChild>
            <Link href={`/dashboard/${sitekickId}`}>CANCEL</Link>
          </Button>
          <Button asChild>
            <Link href={`/dashboard/${sitekickId}`}>Save</Link>
          </Button>
        </div>
      </div>
    </div>
  );
}
