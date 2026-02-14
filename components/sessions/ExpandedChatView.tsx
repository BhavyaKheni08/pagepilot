"use client";

import { useEffect } from "react";
import Link from "next/link";
import { ArrowLeft, BookOpen, Globe, MapPin, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { SessionMessageList } from "./SessionMessageList";

type ExpandedChatViewProps = {
  sitekickId: string;
  sessionId: string;
  visitorEmail: string;
  visitorInitials: string;
  conversationId: string;
  status: string;
  intelligence: {
    browserOs: string;
    ipAddress: string;
    location: string;
    lastActive: string;
  };
  pageJourney: { time: string; path: string; current?: boolean }[];
  messages: { sender: string; timestamp: string; text: string; role: "user" | "agent" }[];
};

export function ExpandedChatView({
  sitekickId,
  sessionId,
  visitorEmail,
  visitorInitials,
  conversationId,
  status,
  intelligence,
  pageJourney,
  messages,
}: ExpandedChatViewProps) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        window.location.href = `/dashboard/${sitekickId}`;
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [sitekickId]);

  return (
    <div className="flex flex-col h-[calc(100vh-3.5rem)]">
      <div className="border-b border-border/40 px-4 py-3 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-4">
          <span className="font-semibold">NEURAL_CMD</span>
          <span className="text-muted-foreground text-sm">{visitorEmail}</span>
        </div>
        <Button variant="ghost" size="sm" asChild>
          <Link href={`/dashboard/${sitekickId}`}>
            <ArrowLeft className="h-4 w-4 mr-1" /> ESC TO EXIT
          </Link>
        </Button>
      </div>
      <div className="flex-1 flex min-h-0">
        <div className="flex-1 flex flex-col min-w-0 border-r border-border/40">
          <div className="px-4 py-3 flex items-center gap-3 border-b border-border/40 shrink-0">
            <Avatar className="h-9 w-9">
              <AvatarFallback className="bg-primary/20 text-primary">{visitorInitials}</AvatarFallback>
            </Avatar>
            <div>
              <p className="text-sm font-medium">{visitorEmail}</p>
              <p className="text-xs text-muted-foreground">
                CONVERSATION #{conversationId} • {status}
              </p>
            </div>
            <Badge className="bg-primary/20 text-primary border-0">LIVE</Badge>
          </div>
          <div className="flex-1 min-h-0 p-4">
            <SessionMessageList messages={messages} />
          </div>
        </div>
        <aside className="w-72 shrink-0 p-4 space-y-6 overflow-y-auto">
          <Card>
            <CardHeader className="pb-2">
              <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
                Intelligence
              </h3>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex items-start gap-2">
                <BookOpen className="h-4 w-4 text-muted-foreground shrink-0 mt-0.5" />
                <span>{intelligence.browserOs}</span>
              </div>
              <div className="flex items-start gap-2">
                <Globe className="h-4 w-4 text-muted-foreground shrink-0 mt-0.5" />
                <span>{intelligence.ipAddress}</span>
              </div>
              <div className="flex items-start gap-2">
                <MapPin className="h-4 w-4 text-muted-foreground shrink-0 mt-0.5" />
                <span>{intelligence.location}</span>
              </div>
              <div className="flex items-start gap-2">
                <Clock className="h-4 w-4 text-muted-foreground shrink-0 mt-0.5" />
                <span>{intelligence.lastActive}</span>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground">
                Page Journey
              </h3>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2 text-sm">
                {pageJourney.map((p) => (
                  <li
                    key={p.time + p.path}
                    className={`flex gap-2 ${p.current ? "text-primary" : "text-muted-foreground"}`}
                  >
                    {p.current && <span className="w-1 bg-primary rounded-full shrink-0" />}
                    <span className="w-10 shrink-0">{p.time}</span>
                    <span className="truncate">{p.path}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  );
}
