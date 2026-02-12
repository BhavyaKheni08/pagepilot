"use client";

import React, { useState, useCallback, useRef, useEffect } from "react";
import {
    Globe,
    Play,
    CheckCircle2,
    AlertCircle,
    Loader2,
    Link2,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { API_BASE } from "@/lib/utils";

type CrawlStatus = "idle" | "crawling" | "done" | "error";

interface CrawlLog {
    url: string;
    status: "ok" | "error";
    timestamp: string;
}

export default function CrawlerPage() {
    const [url, setUrl] = useState("");
    const [depth, setDepth] = useState(2);
    const [maxPages, setMaxPages] = useState(50);
    const [status, setStatus] = useState<CrawlStatus>("idle");
    const [progress, setProgress] = useState(0);
    const [logs, setLogs] = useState<CrawlLog[]>([]);
    const [error, setError] = useState("");
    const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

    // ── Simulate progress polling ────────────────────────────
    const startProgressPolling = useCallback(() => {
        let p = 0;
        intervalRef.current = setInterval(() => {
            p += Math.random() * 8 + 2;
            if (p >= 95) {
                p = 95; // Hold at 95 until the real response comes
                if (intervalRef.current) clearInterval(intervalRef.current);
            }
            setProgress(Math.min(p, 95));
        }, 400);
    }, []);

    const stopPolling = useCallback(() => {
        if (intervalRef.current) {
            clearInterval(intervalRef.current);
            intervalRef.current = null;
        }
    }, []);

    useEffect(() => () => stopPolling(), [stopPolling]);

    // ── Trigger crawl ────────────────────────────────────────
    const handleCrawl = async () => {
        if (!url.trim()) return;

        setStatus("crawling");
        setProgress(0);
        setLogs([]);
        setError("");
        startProgressPolling();

        try {
            const res = await fetch(`${API_BASE}/api/crawl`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    base_url: url.trim(),
                    depth,
                    max_pages: maxPages,
                }),
            });

            stopPolling();

            if (!res.ok) {
                throw new Error(`Server returned ${res.status}`);
            }

            const data = await res.json();
            setProgress(100);
            setStatus("done");
            setLogs(
                (data.pages || []).map((p: { url: string }) => ({
                    url: p.url,
                    status: "ok" as const,
                    timestamp: new Date().toISOString(),
                }))
            );
        } catch (err: unknown) {
            stopPolling();
            setStatus("error");
            setError(
                err instanceof Error ? err.message : "Unknown error"
            );
        }
    };

    return (
        <div className="p-6 lg:p-8 space-y-6 max-w-4xl mx-auto">
            {/* ── Header ──────────────────────────────────────── */}
            <div>
                <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
                    <Globe className="h-6 w-6 text-indigo-400" /> Crawler Control
                </h1>
                <p className="text-muted-foreground text-sm mt-1">
                    Enter a URL to recursively crawl. Content will be chunked and embedded
                    into your knowledge base.
                </p>
            </div>

            {/* ── Config Card ─────────────────────────────────── */}
            <Card>
                <CardHeader>
                    <CardTitle className="text-sm">Target Website</CardTitle>
                    <CardDescription>
                        Provide the base URL. The crawler stays within the same domain.
                    </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                    {/* URL Input */}
                    <div className="flex gap-2">
                        <div className="relative flex-1">
                            <Link2 className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                            <Input
                                id="crawl-url-input"
                                placeholder="https://example.com"
                                value={url}
                                onChange={(e) => setUrl(e.target.value)}
                                className="pl-9"
                                disabled={status === "crawling"}
                            />
                        </div>
                        <Button
                            id="crawl-start-button"
                            onClick={handleCrawl}
                            disabled={!url.trim() || status === "crawling"}
                            className="min-w-[120px]"
                        >
                            {status === "crawling" ? (
                                <>
                                    <Loader2 className="h-4 w-4 animate-spin" /> Crawling…
                                </>
                            ) : (
                                <>
                                    <Play className="h-4 w-4" /> Start Crawl
                                </>
                            )}
                        </Button>
                    </div>

                    {/* Parameters */}
                    <div className="flex gap-4">
                        <div className="flex-1">
                            <label className="text-xs text-muted-foreground mb-1 block">
                                Depth
                            </label>
                            <Input
                                id="crawl-depth-input"
                                type="number"
                                min={1}
                                max={5}
                                value={depth}
                                onChange={(e) => setDepth(Number(e.target.value))}
                                disabled={status === "crawling"}
                            />
                        </div>
                        <div className="flex-1">
                            <label className="text-xs text-muted-foreground mb-1 block">
                                Max Pages
                            </label>
                            <Input
                                id="crawl-max-pages-input"
                                type="number"
                                min={1}
                                max={500}
                                value={maxPages}
                                onChange={(e) => setMaxPages(Number(e.target.value))}
                                disabled={status === "crawling"}
                            />
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* ── Progress ────────────────────────────────────── */}
            {status !== "idle" && (
                <Card>
                    <CardContent className="pt-6 space-y-4">
                        <div className="flex items-center justify-between">
                            <span className="text-sm font-medium">
                                {status === "crawling" && "Crawling…"}
                                {status === "done" && "Crawl Complete"}
                                {status === "error" && "Crawl Failed"}
                            </span>
                            <span className="text-xs text-muted-foreground">
                                {Math.round(progress)}%
                            </span>
                        </div>
                        <Progress value={progress} />

                        {/* Status badge */}
                        <div className="flex items-center gap-2">
                            {status === "done" && (
                                <Badge variant="success">
                                    <CheckCircle2 className="h-3 w-3 mr-1" />
                                    {logs.length} pages crawled
                                </Badge>
                            )}
                            {status === "error" && (
                                <Badge variant="destructive">
                                    <AlertCircle className="h-3 w-3 mr-1" />
                                    {error}
                                </Badge>
                            )}
                        </div>
                    </CardContent>
                </Card>
            )}

            {/* ── Crawl Log ───────────────────────────────────── */}
            {logs.length > 0 && (
                <Card>
                    <CardHeader>
                        <CardTitle className="text-sm">Crawl Log</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="max-h-72 overflow-y-auto space-y-1.5">
                            {logs.map((log, i) => (
                                <div
                                    key={i}
                                    className="flex items-center gap-2 px-3 py-2 rounded-lg bg-muted/50 text-sm"
                                >
                                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
                                    <span className="truncate flex-1 font-mono text-xs">
                                        {log.url}
                                    </span>
                                    <span className="text-[10px] text-muted-foreground shrink-0">
                                        {new Date(log.timestamp).toLocaleTimeString()}
                                    </span>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>
            )}
        </div>
    );
}
