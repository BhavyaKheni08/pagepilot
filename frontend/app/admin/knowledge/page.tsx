"use client";

import React, { useState, useEffect } from "react";
import { Database, FileText, ExternalLink, Search, Hash } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { API_BASE } from "@/lib/utils";

interface Chunk {
    id: number;
    content: string;
    source_url: string;
    title: string;
    headings: string;
    chunk_index: number;
}

const DEMO_CHUNKS: Chunk[] = [
    {
        id: 1,
        content:
            "# Getting Started\n\nPagePilot is an autonomous AI agent that represents your website to visitors. It crawls your content, learns about your product, and engages users in natural conversation.",
        source_url: "https://example.com/docs/getting-started",
        title: "Getting Started Guide",
        headings: "h1: Getting Started",
        chunk_index: 0,
    },
    {
        id: 2,
        content:
            "## Pricing Plans\n\nWe offer three tiers:\n- **Starter**: $29/mo — up to 1,000 conversations\n- **Pro**: $99/mo — unlimited conversations + lead scoring\n- **Enterprise**: Custom — dedicated support & SLA",
        source_url: "https://example.com/pricing",
        title: "Pricing",
        headings: "h1: Pricing > h2: Pricing Plans",
        chunk_index: 0,
    },
    {
        id: 3,
        content:
            "### API Integration\n\nConnect PagePilot to your existing tools via our REST API. Supports webhooks for lead capture, conversation events, and analytics callbacks.",
        source_url: "https://example.com/docs/api",
        title: "API Docs",
        headings: "h1: Docs > h2: Integration > h3: API Integration",
        chunk_index: 2,
    },
    {
        id: 4,
        content:
            "## Competitor Comparison\n\nUnlike traditional chatbots, PagePilot uses a multi-agent architecture (Navigator → Researcher → Closer → Verifier) to ensure every response is grounded, on-brand, and conversion-optimized.",
        source_url: "https://example.com/why-pagepilot",
        title: "Why PagePilot",
        headings: "h1: Why PagePilot > h2: Competitor Comparison",
        chunk_index: 1,
    },
];

export default function KnowledgePage() {
    const [chunks, setChunks] = useState<Chunk[]>(DEMO_CHUNKS);
    const [search, setSearch] = useState("");
    const [expanded, setExpanded] = useState<number | null>(null);

    useEffect(() => {
        (async () => {
            try {
                const res = await fetch(`${API_BASE}/api/knowledge`);
                if (res.ok) {
                    const data = await res.json();
                    if (Array.isArray(data) && data.length > 0) setChunks(data);
                }
            } catch {
                // keep demo data
            }
        })();
    }, []);

    const filtered = chunks.filter(
        (c) =>
            c.content.toLowerCase().includes(search.toLowerCase()) ||
            c.source_url.toLowerCase().includes(search.toLowerCase()) ||
            c.title.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="p-6 lg:p-8 space-y-6 max-w-5xl mx-auto">
            {/* ── Header ──────────────────────────────────────── */}
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
                        <Database className="h-6 w-6 text-violet-400" /> Knowledge Base
                    </h1>
                    <p className="text-muted-foreground text-sm mt-1">
                        Browse stored Markdown chunks and their source URLs.
                    </p>
                </div>
                <div className="flex items-center gap-3">
                    <Badge variant="outline">
                        <Hash className="h-3 w-3 mr-1" />
                        {chunks.length} chunks
                    </Badge>
                    <div className="relative w-64">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                            id="kb-search-input"
                            placeholder="Search chunks…"
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="pl-9"
                        />
                    </div>
                </div>
            </div>

            {/* ── Chunks List ─────────────────────────────────── */}
            <div className="space-y-3">
                {filtered.map((chunk) => (
                    <Card
                        key={chunk.id}
                        className={`cursor-pointer transition-all duration-200 ${expanded === chunk.id
                                ? "ring-1 ring-[var(--primary)]/30"
                                : "hover:border-[var(--primary)]/20"
                            }`}
                        onClick={() =>
                            setExpanded(expanded === chunk.id ? null : chunk.id)
                        }
                    >
                        <CardContent className="p-4">
                            {/* Top row */}
                            <div className="flex items-start justify-between gap-4">
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 mb-1">
                                        <FileText className="h-4 w-4 text-indigo-400 shrink-0" />
                                        <span className="font-medium text-sm truncate">
                                            {chunk.title || "Untitled"}
                                        </span>
                                        <Badge variant="outline" className="text-[10px] shrink-0">
                                            #{chunk.chunk_index}
                                        </Badge>
                                    </div>
                                    <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                                        <ExternalLink className="h-3 w-3" />
                                        <span className="truncate font-mono">
                                            {chunk.source_url}
                                        </span>
                                    </div>
                                    {chunk.headings && (
                                        <p className="text-[11px] text-muted-foreground mt-1 truncate">
                                            📑 {chunk.headings}
                                        </p>
                                    )}
                                </div>
                            </div>

                            {/* Expanded content */}
                            {expanded === chunk.id && (
                                <div className="mt-4 pt-4 border-t border-border">
                                    <pre className="text-xs leading-relaxed whitespace-pre-wrap bg-muted/50 rounded-lg p-4 max-h-64 overflow-y-auto font-mono">
                                        {chunk.content}
                                    </pre>
                                </div>
                            )}
                        </CardContent>
                    </Card>
                ))}

                {filtered.length === 0 && (
                    <Card>
                        <CardContent className="p-8 text-center text-muted-foreground">
                            No chunks match your search.
                        </CardContent>
                    </Card>
                )}
            </div>
        </div>
    );
}
