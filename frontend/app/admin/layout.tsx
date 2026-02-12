"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
    LayoutDashboard,
    Globe,
    Users,
    Database,
    MessageSquare,
    Settings,
    Compass,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
    { href: "/admin", label: "Dashboard", icon: LayoutDashboard },
    { href: "/admin/crawler", label: "Crawler", icon: Globe },
    { href: "/admin/leads", label: "Leads", icon: Users },
    { href: "/admin/knowledge", label: "Knowledge Base", icon: Database },
    { href: "/widget/chat", label: "Chat Preview", icon: MessageSquare },
];

export default function AdminLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    const pathname = usePathname();

    return (
        <div className="flex h-screen overflow-hidden">
            {/* ── Sidebar ─────────────────────────────────────── */}
            <aside className="hidden md:flex w-64 flex-col bg-sidebar-bg text-sidebar-fg border-r border-white/5">
                {/* Logo */}
                <div className="flex items-center gap-3 px-6 py-5 border-b border-white/5">
                    <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg">
                        <Compass className="h-5 w-5 text-white" />
                    </div>
                    <div>
                        <h1 className="text-base font-bold tracking-tight text-white">
                            PagePilot
                        </h1>
                        <p className="text-[10px] text-slate-400 uppercase tracking-widest">
                            Admin Console
                        </p>
                    </div>
                </div>

                {/* Nav */}
                <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
                    {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
                        const active = pathname === href;
                        return (
                            <Link
                                key={href}
                                href={href}
                                className={cn(
                                    "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200",
                                    active
                                        ? "bg-sidebar-active/20 text-white shadow-sm"
                                        : "text-slate-400 hover:text-white hover:bg-white/5"
                                )}
                            >
                                <Icon
                                    className={cn(
                                        "h-4.5 w-4.5 transition-colors",
                                        active ? "text-indigo-400" : ""
                                    )}
                                />
                                {label}
                                {active && (
                                    <span className="ml-auto h-1.5 w-1.5 rounded-full bg-indigo-400 animate-pulse" />
                                )}
                            </Link>
                        );
                    })}
                </nav>

                {/* Footer */}
                <div className="p-4 border-t border-white/5">
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                        <Settings className="h-3.5 w-3.5" />
                        <span>v0.1.0 · LangGraph</span>
                    </div>
                </div>
            </aside>

            {/* ── Main content ────────────────────────────────── */}
            <main className="flex-1 overflow-y-auto bg-background">
                {children}
            </main>
        </div>
    );
}
