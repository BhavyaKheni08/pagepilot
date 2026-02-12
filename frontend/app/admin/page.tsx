"use client";

import React from "react";
import {
    Globe,
    Users,
    Database,
    Activity,
    ArrowUpRight,
    BarChart3,
    Zap,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const STATS = [
    {
        label: "Pages Crawled",
        value: "—",
        change: "Ready to crawl",
        icon: Globe,
        color: "text-indigo-400",
        bg: "bg-indigo-500/10",
    },
    {
        label: "Leads Captured",
        value: "0",
        change: "No leads yet",
        icon: Users,
        color: "text-emerald-400",
        bg: "bg-emerald-500/10",
    },
    {
        label: "KB Chunks",
        value: "0",
        change: "Empty knowledge base",
        icon: Database,
        color: "text-violet-400",
        bg: "bg-violet-500/10",
    },
    {
        label: "Conversations",
        value: "0",
        change: "Widget not deployed",
        icon: Activity,
        color: "text-amber-400",
        bg: "bg-amber-500/10",
    },
];

export default function AdminDashboard() {
    return (
        <div className="p-6 lg:p-8 space-y-8 max-w-7xl mx-auto">
            {/* ── Header ──────────────────────────────────────── */}
            <div>
                <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
                <p className="text-muted-foreground text-sm mt-1">
                    Welcome to PagePilot. Configure your AI site representative below.
                </p>
            </div>

            {/* ── Stats Grid ──────────────────────────────────── */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {STATS.map((s) => (
                    <Card key={s.label} className="group relative overflow-hidden">
                        <CardContent className="p-5">
                            <div className="flex items-center justify-between">
                                <div className={`p-2.5 rounded-lg ${s.bg}`}>
                                    <s.icon className={`h-5 w-5 ${s.color}`} />
                                </div>
                                <ArrowUpRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
                            </div>
                            <div className="mt-4">
                                <p className="text-2xl font-bold">{s.value}</p>
                                <p className="text-xs text-muted-foreground mt-0.5">
                                    {s.label}
                                </p>
                            </div>
                            <p className="text-[11px] text-muted-foreground mt-2">
                                {s.change}
                            </p>
                        </CardContent>
                        {/* Gradient accent line */}
                        <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-[var(--primary)] to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                    </Card>
                ))}
            </div>

            {/* ── Quick Actions ───────────────────────────────── */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <QuickAction
                    icon={<Zap className="h-5 w-5 text-indigo-400" />}
                    title="Crawl a Website"
                    description="Enter a URL to scrape and build your knowledge base."
                    href="/admin/crawler"
                />
                <QuickAction
                    icon={<BarChart3 className="h-5 w-5 text-emerald-400" />}
                    title="View Leads"
                    description="See captured leads scored by the Closer agent."
                    href="/admin/leads"
                />
                <QuickAction
                    icon={<Database className="h-5 w-5 text-violet-400" />}
                    title="Browse KB"
                    description="Inspect stored chunks and their source URLs."
                    href="/admin/knowledge"
                />
            </div>
        </div>
    );
}

function QuickAction({
    icon,
    title,
    description,
    href,
}: {
    icon: React.ReactNode;
    title: string;
    description: string;
    href: string;
}) {
    return (
        <a href={href}>
            <Card className="cursor-pointer group hover:border-[var(--primary)]/30 transition-colors h-full">
                <CardHeader className="pb-2">
                    <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-muted">{icon}</div>
                        <CardTitle className="text-sm">{title}</CardTitle>
                    </div>
                </CardHeader>
                <CardContent>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                        {description}
                    </p>
                </CardContent>
            </Card>
        </a>
    );
}
