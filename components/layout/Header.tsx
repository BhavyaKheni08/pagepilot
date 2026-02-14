"use client";

import Link from "next/link";
import { Bell } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { cn } from "@/lib/utils";

function SitekickLogoIcon({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "relative inline-flex h-5 w-5 shrink-0 rounded border border-current",
        className
      )}
      aria-hidden
    >
      <span className="absolute inset-0 m-auto h-1 w-1 rounded-full bg-current opacity-80" />
    </span>
  );
}

export function Header() {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/40 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="w-full flex h-14 items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-8">
          <Link
            href="/"
            className="flex items-center gap-2 font-semibold tracking-tight text-foreground"
          >
            <SitekickLogoIcon className="text-foreground" />
            <span>SITEKICK</span>
          </Link>
          <span className="hidden md:inline text-border/60 text-lg font-light select-none">|</span>
          <nav className="hidden md:flex items-center gap-6 text-sm text-foreground">
            <Link href="/" className="transition-colors hover:text-foreground/80">
              Home
            </Link>
            <Link href="/my-sitekicks" className="transition-colors hover:text-foreground/80">
              My Sitekicks
            </Link>
          </nav>
        </div>
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-foreground border border-border/60 rounded-md px-3 py-1.5 tracking-wide">
            <span className="h-1.5 w-1.5 rounded-full bg-teal-500" aria-hidden />
            SYSTEM ONLINE
          </span>
          <Button variant="ghost" size="icon" aria-label="Notifications" className="text-foreground">
            <Bell className="h-4 w-4" />
          </Button>
          <Avatar className="h-8 w-8 border border-border">
            <AvatarFallback className="bg-muted text-muted-foreground text-xs">
              U
            </AvatarFallback>
          </Avatar>
        </div>
      </div>
    </header>
  );
}
