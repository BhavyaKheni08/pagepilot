"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Smile } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { createSource, hasApiConfig } from "@/lib/api/client";

const HTTPS_PREFIX = "https://";

function isValidDomain(value: string): boolean {
  if (!value || value.length < 3) return false;
  const withProtocol = value.startsWith("http") ? value : `${HTTPS_PREFIX}${value}`;
  try {
    const u = new URL(withProtocol);
    return u.protocol === "https:" && (u.hostname.endsWith(".com") || u.hostname.endsWith(".io") || u.hostname.includes("."));
  } catch {
    return false;
  }
}

function domainToSitekickId(raw: string): string {
  return "sk-" + raw.replace(/\./g, "-").replace(/^www-/, "");
}

export function CreateSitekickForm() {
  const router = useRouter();
  const [domain, setDomain] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const raw = domain.trim().replace(/^https?:\/\//i, "");
    if (!raw) {
      setError("Please enter a domain");
      return;
    }
    if (!isValidDomain(raw)) {
      setError("Please enter a valid domain (e.g. your-domain.com)");
      return;
    }
    const sitekickId = domainToSitekickId(raw);
    const url = raw.startsWith("http") ? raw : `${HTTPS_PREFIX}${raw}`;

    if (hasApiConfig()) {
      setLoading(true);
      try {
        await createSource(url, false);
        router.push(`/dashboard/${sitekickId}`);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to scrape and index URL");
      } finally {
        setLoading(false);
      }
    } else {
      router.push(`/dashboard/${sitekickId}`);
    }
  };

  return (
    <div className="flex flex-col items-center gap-8 w-full max-w-xl mx-auto">
      {/* Pill callout with globe + cyan border and text */}
      <div className="inline-flex items-center gap-2 rounded-full border border-primary/60 px-4 py-2 text-primary text-xs font-medium uppercase tracking-widest">
        <Smile className="h-3.5 w-3.5 shrink-0" />
        <span>PROVIDE FOOD TO YOUR SITEKICK</span>
      </div>

      <h1 className="text-4xl font-bold tracking-tight text-center text-foreground">
        Create a Sitekick
      </h1>
      <p className="text-muted-foreground text-center text-sm">
        Enter the website address to begin crawling and data extraction.
      </p>

      <form onSubmit={handleSubmit} className="w-full flex flex-col sm:flex-row gap-3 sm:gap-0">
        <div
          className={cn(
            "flex flex-1 h-11 rounded-md sm:rounded-l-md sm:rounded-r-none border border-input overflow-hidden bg-muted/60",
            error && "border-destructive"
          )}
        >
          <span className="flex items-center h-full px-4 text-sm text-foreground border-r border-border bg-muted font-medium shrink-0">
            HTTPS://
          </span>
          <Input
            type="text"
            placeholder="your-domain.com"
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            className="h-full border-0 bg-transparent focus-visible:ring-0 focus-visible:ring-offset-0 rounded-none placeholder:text-muted-foreground min-w-0"
            aria-invalid={!!error}
          />
        </div>
        <Button
          type="submit"
          disabled={loading}
          className="shrink-0 rounded-md sm:rounded-l-none sm:rounded-r-md h-11 px-6 gap-2 bg-primary text-primary-foreground hover:bg-primary/90 text-sm font-medium"
        >
          {loading ? "Scraping…" : "INITIALIZE"} <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
      {error && <p className="text-sm text-destructive">{error}</p>}
    </div>
  );
}
