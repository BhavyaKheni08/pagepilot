"use client";

import React, { useState, useEffect } from "react";
import {
    Users,
    Mail,
    Building2,
    ArrowUpDown,
    Star,
    Search,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { API_BASE } from "@/lib/utils";

interface Lead {
    id: number;
    email: string;
    name: string;
    is_business_email: boolean;
    is_priority: boolean;
    user_intent_score: number;
    cta_type: string | null;
    captured_at: string;
}

// Demo / placeholder leads (shown when backend is unavailable)
const DEMO_LEADS: Lead[] = [
    {
        id: 1,
        email: "sarah@acme-corp.com",
        name: "Sarah Chen",
        is_business_email: true,
        is_priority: true,
        user_intent_score: 85,
        cta_type: "hard_cta",
        captured_at: new Date().toISOString(),
    },
    {
        id: 2,
        email: "dev.mike@gmail.com",
        name: "Mike Ross",
        is_business_email: false,
        is_priority: false,
        user_intent_score: 55,
        cta_type: "soft_pivot",
        captured_at: new Date(Date.now() - 3600000).toISOString(),
    },
    {
        id: 3,
        email: "engineering@startup.io",
        name: "Alex Rivera",
        is_business_email: true,
        is_priority: true,
        user_intent_score: 110,
        cta_type: "hard_cta",
        captured_at: new Date(Date.now() - 7200000).toISOString(),
    },
    {
        id: 4,
        email: "info@techfirm.dev",
        name: "Jordan Park",
        is_business_email: true,
        is_priority: true,
        user_intent_score: 70,
        cta_type: "hard_cta",
        captured_at: new Date(Date.now() - 10000000).toISOString(),
    },
    {
        id: 5,
        email: "hello@outlook.com",
        name: "",
        is_business_email: false,
        is_priority: false,
        user_intent_score: 30,
        cta_type: null,
        captured_at: new Date(Date.now() - 20000000).toISOString(),
    },
];

export default function LeadsPage() {
    const [leads, setLeads] = useState<Lead[]>(DEMO_LEADS);
    const [search, setSearch] = useState("");
    const [sortDesc, setSortDesc] = useState(true);

    // Try fetching from backend
    useEffect(() => {
        (async () => {
            try {
                const res = await fetch(`${API_BASE}/api/leads`);
                if (res.ok) {
                    const data = await res.json();
                    if (Array.isArray(data) && data.length > 0) setLeads(data);
                }
            } catch {
                // Backend not available — keep demo data
            }
        })();
    }, []);

    const filtered = leads
        .filter(
            (l) =>
                l.email.toLowerCase().includes(search.toLowerCase()) ||
                l.name.toLowerCase().includes(search.toLowerCase())
        )
        .sort((a, b) =>
            sortDesc
                ? b.user_intent_score - a.user_intent_score
                : a.user_intent_score - b.user_intent_score
        );

    const scoreColor = (score: number) => {
        if (score >= 70) return "text-emerald-400";
        if (score >= 40) return "text-amber-400";
        return "text-slate-400";
    };

    const scoreBg = (score: number) => {
        if (score >= 70) return "bg-emerald-500/10";
        if (score >= 40) return "bg-amber-500/10";
        return "bg-slate-500/10";
    };

    return (
        <div className="p-6 lg:p-8 space-y-6 max-w-6xl mx-auto">
            {/* ── Header ──────────────────────────────────────── */}
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <div>
                    <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
                        <Users className="h-6 w-6 text-emerald-400" /> Lead Tracker
                    </h1>
                    <p className="text-muted-foreground text-sm mt-1">
                        Users captured by the Closer Agent, sorted by conversion readiness.
                    </p>
                </div>
                <div className="relative w-full sm:w-64">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                        id="lead-search-input"
                        placeholder="Search by name or email…"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="pl-9"
                    />
                </div>
            </div>

            {/* ── Summary Cards ───────────────────────────────── */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <SummaryCard
                    label="Total Leads"
                    value={leads.length}
                    icon={<Users className="h-4 w-4 text-indigo-400" />}
                />
                <SummaryCard
                    label="Business Emails"
                    value={leads.filter((l) => l.is_business_email).length}
                    icon={<Building2 className="h-4 w-4 text-emerald-400" />}
                />
                <SummaryCard
                    label="High Priority"
                    value={leads.filter((l) => l.user_intent_score >= 70).length}
                    icon={<Star className="h-4 w-4 text-amber-400" />}
                />
            </div>

            {/* ── Table ───────────────────────────────────────── */}
            <Card>
                <CardContent className="p-0">
                    <div className="overflow-x-auto">
                        <table className="w-full text-sm" id="leads-table">
                            <thead>
                                <tr className="border-b border-border">
                                    <th className="text-left p-4 text-muted-foreground font-medium">
                                        Lead
                                    </th>
                                    <th className="text-left p-4 text-muted-foreground font-medium">
                                        Email
                                    </th>
                                    <th
                                        className="text-left p-4 text-muted-foreground font-medium cursor-pointer select-none hover:text-foreground transition-colors"
                                        onClick={() => setSortDesc(!sortDesc)}
                                    >
                                        <span className="inline-flex items-center gap-1">
                                            Score
                                            <ArrowUpDown className="h-3.5 w-3.5" />
                                        </span>
                                    </th>
                                    <th className="text-left p-4 text-muted-foreground font-medium">
                                        Type
                                    </th>
                                    <th className="text-left p-4 text-muted-foreground font-medium">
                                        CTA
                                    </th>
                                    <th className="text-left p-4 text-muted-foreground font-medium">
                                        Captured
                                    </th>
                                </tr>
                            </thead>
                            <tbody>
                                {filtered.map((lead) => (
                                    <tr
                                        key={lead.id}
                                        className="border-b border-border/50 hover:bg-muted/30 transition-colors"
                                    >
                                        {/* Name */}
                                        <td className="p-4">
                                            <div className="flex items-center gap-2.5">
                                                <div className="h-8 w-8 rounded-full bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center text-xs font-bold text-white uppercase shrink-0">
                                                    {lead.name
                                                        ? lead.name
                                                            .split(" ")
                                                            .map((n) => n[0])
                                                            .join("")
                                                            .slice(0, 2)
                                                        : "?"}
                                                </div>
                                                <div>
                                                    <p className="font-medium">
                                                        {lead.name || "Anonymous"}
                                                    </p>
                                                    {lead.is_priority && (
                                                        <Badge
                                                            variant="success"
                                                            className="mt-0.5 text-[10px] py-0"
                                                        >
                                                            Priority
                                                        </Badge>
                                                    )}
                                                </div>
                                            </div>
                                        </td>

                                        {/* Email */}
                                        <td className="p-4">
                                            <div className="flex items-center gap-1.5">
                                                <Mail className="h-3.5 w-3.5 text-muted-foreground" />
                                                <span className="font-mono text-xs">{lead.email}</span>
                                                {lead.is_business_email && (
                                                    <Building2 className="h-3.5 w-3.5 text-emerald-500" />
                                                )}
                                            </div>
                                        </td>

                                        {/* Score */}
                                        <td className="p-4">
                                            <span
                                                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-bold ${scoreColor(lead.user_intent_score)} ${scoreBg(lead.user_intent_score)}`}
                                            >
                                                {lead.user_intent_score}
                                            </span>
                                        </td>

                                        {/* Email type */}
                                        <td className="p-4">
                                            <Badge
                                                variant={
                                                    lead.is_business_email ? "success" : "outline"
                                                }
                                            >
                                                {lead.is_business_email ? "Business" : "Personal"}
                                            </Badge>
                                        </td>

                                        {/* CTA */}
                                        <td className="p-4">
                                            {lead.cta_type ? (
                                                <Badge
                                                    variant={
                                                        lead.cta_type === "hard_cta"
                                                            ? "default"
                                                            : "warning"
                                                    }
                                                >
                                                    {lead.cta_type === "hard_cta"
                                                        ? "Hard CTA"
                                                        : "Soft Pivot"}
                                                </Badge>
                                            ) : (
                                                <span className="text-xs text-muted-foreground">—</span>
                                            )}
                                        </td>

                                        {/* Captured At */}
                                        <td className="p-4 text-xs text-muted-foreground">
                                            {new Date(lead.captured_at).toLocaleString()}
                                        </td>
                                    </tr>
                                ))}
                                {filtered.length === 0 && (
                                    <tr>
                                        <td
                                            colSpan={6}
                                            className="p-8 text-center text-muted-foreground"
                                        >
                                            No leads match your search.
                                        </td>
                                    </tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                </CardContent>
            </Card>
        </div>
    );
}

function SummaryCard({
    label,
    value,
    icon,
}: {
    label: string;
    value: number;
    icon: React.ReactNode;
}) {
    return (
        <Card>
            <CardContent className="p-4 flex items-center gap-3">
                <div className="p-2 rounded-lg bg-muted">{icon}</div>
                <div>
                    <p className="text-xl font-bold">{value}</p>
                    <p className="text-xs text-muted-foreground">{label}</p>
                </div>
            </CardContent>
        </Card>
    );
}
