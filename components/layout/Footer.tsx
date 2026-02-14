import { Lock, ChevronsRight } from "lucide-react";
import { cn } from "@/lib/utils";

export function Footer({ className }: { className?: string }) {
  return (
    <footer className={cn("border-t border-border/40 bg-background/60", className)}>
      <div className="w-full flex h-12 items-center justify-between px-4 sm:px-6 lg:px-8 text-xs text-foreground">
        <div className="flex items-center gap-6">
          <span className="flex items-center gap-1.5">
            <Lock className="h-3.5 w-3.5 text-foreground/80" />
            SECURE HANDSHAKE
          </span>
          <span className="flex items-center gap-1.5">
            <ChevronsRight className="h-3.5 w-3.5 text-foreground/80" />
            LATENCY: 14MS
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-green-500" aria-hidden />
          SITEKICK: OPTIMAL
        </div>
      </div>
    </footer>
  );
}
