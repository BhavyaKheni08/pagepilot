"use client";

import { useState, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Bot, Send, User, Brain, RefreshCw, UserCircle } from "lucide-react";
import { ask, hasApiConfig } from "@/lib/api/client";

type Message = { role: "bot" | "user"; text: string };

type SitekickChatCardProps = {
  sitekickId: string;
  sourceUrl: string;
};

export function SitekickChatCard({ sitekickId, sourceUrl }: SitekickChatCardProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string>("");

  // Load from localStorage on mount
  useEffect(() => {
    const savedMessages = localStorage.getItem(`sitekick_messages_${sitekickId}`);
    const savedSessionId = localStorage.getItem(`sitekick_session_${sitekickId}`);

    if (savedMessages) {
      try {
        setMessages(JSON.parse(savedMessages));
      } catch (e) {
        console.error("Failed to parse saved messages", e);
      }
    }

    if (savedSessionId) {
      setSessionId(savedSessionId);
    } else {
      const newSid = `sess_${Date.now()}`;
      setSessionId(newSid);
      localStorage.setItem(`sitekick_session_${sitekickId}`, newSid);
    }
  }, [sitekickId]);

  // Save messages to localStorage when they change
  useEffect(() => {
    if (messages.length > 0) {
      localStorage.setItem(`sitekick_messages_${sitekickId}`, JSON.stringify(messages));
    }
  }, [messages, sitekickId]);

  const handleRefresh = useCallback(() => {
    setMessages([]);
    localStorage.removeItem(`sitekick_messages_${sitekickId}`);
    setError(null);
    const newSid = `sess_${Date.now()}`;
    setSessionId(newSid);
    localStorage.setItem(`sitekick_session_${sitekickId}`, newSid);
  }, [sitekickId]);

  const router = useRouter();

  const handleSend = useCallback(async () => {
    const text = input.trim();
    if (!text || !hasApiConfig()) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text }]);
    setIsTyping(true);
    setError(null);
    try {
      const history = messages.map((m) => ({
        role: m.role as "user" | "assistant",
        content: m.text,
      }));
      const { answer } = await ask(sourceUrl, text, history, sessionId);
      setMessages((prev) => [...prev, { role: "bot", text: answer }]);

      // Refresh the page data (Pulse Stream)
      router.refresh();
    } catch (e) {
      const errMsg = e instanceof Error ? e.message : "Request failed";
      setError(errMsg);
      setMessages((prev) => [...prev, { role: "bot", text: `Error: ${errMsg}` }]);
    } finally {
      setIsTyping(false);
    }
  }, [input, sourceUrl, messages, router, sessionId]);

  const canSend = hasApiConfig();

  return (
    <Card className="flex flex-col h-full min-h-0">
      <CardHeader className="flex flex-row items-center justify-between pb-2 shrink-0">
        <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground flex items-center gap-2">
          <Brain className="h-4 w-4 text-muted-foreground" />
          Sitekick
        </h3>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={handleRefresh}
            className="rounded-md p-1 text-muted-foreground hover:text-foreground hover:bg-muted/50"
            aria-label="Refresh chat"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <button
            type="button"
            className="rounded-md p-1 text-muted-foreground hover:text-foreground hover:bg-muted/50"
            aria-label="User"
          >
            <UserCircle className="h-4 w-4" />
          </button>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col flex-1 min-h-0 p-3 space-y-3 overflow-hidden">
        <div className="flex-1 overflow-y-auto space-y-2 pr-1">
          {messages.length === 0 && !isTyping && (
            <p className="text-xs text-muted-foreground">
              {canSend ? "Ask anything about the indexed page." : "Set NEXT_PUBLIC_SITEKICK_API to chat."}
            </p>
          )}
          {messages.map((m, i) => (
            <div
              key={i}
              className={`flex gap-2 ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {m.role === "bot" && (
                <div className="shrink-0 h-6 w-6 rounded-full bg-muted flex items-center justify-center">
                  <Bot className="h-3 w-3 text-muted-foreground" />
                </div>
              )}
              <div
                className={`rounded-lg px-3 py-2 text-sm max-w-[85%] whitespace-pre-wrap ${m.role === "user"
                  ? "bg-primary text-primary-foreground"
                  : "bg-muted text-foreground"
                  }`}
              >
                {m.text}
              </div>
              {m.role === "user" && (
                <div className="shrink-0 h-6 w-6 rounded-full bg-muted flex items-center justify-center">
                  <User className="h-3 w-3 text-muted-foreground" />
                </div>
              )}
            </div>
          ))}
          {isTyping && (
            <div className="flex gap-2 justify-start">
              <div className="shrink-0 h-6 w-6 rounded-full bg-muted flex items-center justify-center">
                <Bot className="h-3 w-3 text-muted-foreground" />
              </div>
              <div className="rounded-lg px-3 py-2 text-sm bg-muted text-foreground animate-pulse">
                ...
              </div>
            </div>
          )}
        </div>
        <div className="flex gap-2 shrink-0">
          <Input
            placeholder={canSend ? "Ask the brain..." : "API not configured"}
            className="flex-1"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
            readOnly={!canSend}
            disabled={isTyping}
          />
          <Button
            size="icon"
            className="shrink-0 bg-primary text-primary-foreground hover:bg-primary/90"
            onClick={handleSend}
            disabled={!canSend || isTyping || !input.trim()}
          >
            <Send className="h-4 w-4" />
          </Button>
        </div>
        <p className="text-[10px] text-muted-foreground tracking-wide">NEURAL ENGINE V4.2</p>
      </CardContent>
    </Card>
  );
}
