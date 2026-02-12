"use client";

import React, {
    useState,
    useRef,
    useEffect,
    useCallback,
    useMemo,
} from "react";
import { motion, AnimatePresence } from "framer-motion";
import ReactMarkdown from "react-markdown";
import {
    Send,
    Bot,
    User,
    Loader2,
    Compass,
    Sparkles,
    X,
} from "lucide-react";
import { API_BASE } from "@/lib/utils";

/* ─── Types ──────────────────────────────────────────────── */
interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    timestamp: Date;
}

interface SessionMetrics {
    user_intent_score: number;
    cta_triggered: boolean;
    cta_type: string | null;
}

/* ─── Animation Variants ─────────────────────────────────── */
const messageVariants = {
    initial: { opacity: 0, y: 16, scale: 0.96 },
    animate: {
        opacity: 1,
        y: 0,
        scale: 1,
        transition: { duration: 0.3, ease: [0.16, 1, 0.3, 1] as [number, number, number, number] },
    },
    exit: { opacity: 0, y: -8, scale: 0.96, transition: { duration: 0.15 } },
};

const typingVariants = {
    initial: { opacity: 0, scale: 0.8 },
    animate: {
        opacity: 1,
        scale: 1,
        transition: { duration: 0.2 },
    },
    exit: { opacity: 0, scale: 0.8, transition: { duration: 0.15 } },
};

/* ─── Chat Page ──────────────────────────────────────────── */
export default function ChatPage() {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [sessionMetrics, setSessionMetrics] = useState<SessionMetrics>({
        user_intent_score: 0,
        cta_triggered: false,
        cta_type: null,
    });

    // Lead capture
    const [leadName, setLeadName] = useState("");
    const [leadEmail, setLeadEmail] = useState("");
    const [showLeadCapture, setShowLeadCapture] = useState(false);

    const scrollRef = useRef<HTMLDivElement>(null);
    const inputRef = useRef<HTMLInputElement>(null);

    // Auto-scroll on new messages
    useEffect(() => {
        scrollRef.current?.scrollTo({
            top: scrollRef.current.scrollHeight,
            behavior: "smooth",
        });
    }, [messages, isLoading]);

    // Focus input on mount
    useEffect(() => {
        inputRef.current?.focus();
    }, []);

    // Show lead capture when score crosses 70
    useEffect(() => {
        if (sessionMetrics.user_intent_score >= 70 && !showLeadCapture) {
            setShowLeadCapture(true);
        }
    }, [sessionMetrics.user_intent_score, showLeadCapture]);

    /* ── Send message ──────────────────────────────────────── */
    const sendMessage = useCallback(async () => {
        const text = input.trim();
        if (!text || isLoading) return;

        const userMsg: Message = {
            id: crypto.randomUUID(),
            role: "user",
            content: text,
            timestamp: new Date(),
        };

        setMessages((prev) => [...prev, userMsg]);
        setInput("");
        setIsLoading(true);

        try {
            const payload: Record<string, unknown> = {
                message: text,
                conversation_history: messages.map((m) => ({
                    role: m.role,
                    content: m.content,
                })),
            };

            // Attach lead info if captured
            if (leadEmail) payload.lead_email = leadEmail;
            if (leadName) payload.lead_name = leadName;

            const res = await fetch(`${API_BASE}/api/chat`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });

            if (!res.ok) throw new Error("Backend error");

            const data = await res.json();

            const aiMsg: Message = {
                id: crypto.randomUUID(),
                role: "assistant",
                content:
                    data.response ||
                    data.verified_response ||
                    data.closer_response ||
                    "I'm sorry, I couldn't generate a response.",
                timestamp: new Date(),
            };

            setMessages((prev) => [...prev, aiMsg]);

            if (data.session_metrics) {
                setSessionMetrics(data.session_metrics);
            }
        } catch {
            // Fallback response for demo
            const fallback: Message = {
                id: crypto.randomUUID(),
                role: "assistant",
                content:
                    "👋 Thanks for your message! I'm **PagePilot**, your AI site assistant.\n\n> The backend isn't connected yet — once it's running, I'll have full access to the knowledge base.\n\nIn the meantime, you can set up the backend with:\n```bash\ndocker compose -f docker/docker-compose.yaml up -d\n```",
                timestamp: new Date(),
            };
            setMessages((prev) => [...prev, fallback]);
        } finally {
            setIsLoading(false);
        }
    }, [input, isLoading, messages, leadEmail, leadName]);

    /* ── Key handler ───────────────────────────────────────── */
    const handleKeyDown = useCallback(
        (e: React.KeyboardEvent) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        },
        [sendMessage]
    );

    /* ── Render ────────────────────────────────────────────── */
    return (
        <div className="h-screen w-full max-w-[420px] mx-auto flex flex-col bg-background">
            {/* ── Header ────────────────────────────────────────── */}
            <header className="flex items-center gap-3 px-4 py-3 border-b border-border bg-card/80 backdrop-blur-sm">
                <div className="h-9 w-9 rounded-full bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg animate-pulse-glow">
                    <Compass className="h-4.5 w-4.5 text-white" />
                </div>
                <div className="flex-1">
                    <h2 className="text-sm font-semibold">PagePilot</h2>
                    <p className="text-[11px] text-muted-foreground flex items-center gap-1">
                        <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 inline-block" />
                        Online · AI Assistant
                    </p>
                </div>
                {sessionMetrics.user_intent_score > 0 && (
                    <div className="px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 text-[10px] font-bold">
                        Score: {sessionMetrics.user_intent_score}
                    </div>
                )}
            </header>

            {/* ── Messages ──────────────────────────────────────── */}
            <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-4 space-y-3">
                {/* Welcome */}
                {messages.length === 0 && (
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.5, delay: 0.2 }}
                        className="text-center py-12"
                    >
                        <div className="h-16 w-16 mx-auto rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-xl mb-4">
                            <Sparkles className="h-8 w-8 text-white" />
                        </div>
                        <h3 className="text-lg font-semibold mb-1">
                            Welcome to PagePilot
                        </h3>
                        <p className="text-sm text-muted-foreground max-w-[280px] mx-auto leading-relaxed">
                            I&apos;m your AI site assistant. Ask me anything about the product,
                            pricing, or features!
                        </p>

                        {/* Quick prompts */}
                        <div className="flex flex-wrap justify-center gap-2 mt-6">
                            {[
                                "What features do you offer?",
                                "How does pricing work?",
                                "Compare to competitors",
                            ].map((prompt) => (
                                <button
                                    key={prompt}
                                    onClick={() => {
                                        setInput(prompt);
                                        setTimeout(() => sendMessage(), 50);
                                    }}
                                    className="px-3 py-1.5 rounded-full border border-border text-xs text-muted-foreground hover:text-foreground hover:border-[var(--primary)]/30 transition-colors cursor-pointer"
                                >
                                    {prompt}
                                </button>
                            ))}
                        </div>
                    </motion.div>
                )}

                <AnimatePresence mode="popLayout">
                    {messages.map((msg) => (
                        <motion.div
                            key={msg.id}
                            layout
                            variants={messageVariants}
                            initial="initial"
                            animate="animate"
                            exit="exit"
                            className={`flex gap-2.5 ${msg.role === "user" ? "justify-end" : "justify-start"
                                }`}
                        >
                            {msg.role === "assistant" && (
                                <div className="h-7 w-7 rounded-full bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shrink-0 mt-1">
                                    <Bot className="h-3.5 w-3.5 text-white" />
                                </div>
                            )}

                            <div
                                className={`max-w-[80%] px-4 py-2.5 text-sm leading-relaxed ${msg.role === "user" ? "chat-bubble-user" : "chat-bubble-ai"
                                    }`}
                            >
                                {msg.role === "assistant" ? (
                                    <div className="chat-markdown">
                                        <ReactMarkdown>{msg.content}</ReactMarkdown>
                                    </div>
                                ) : (
                                    msg.content
                                )}
                            </div>

                            {msg.role === "user" && (
                                <div className="h-7 w-7 rounded-full bg-muted flex items-center justify-center shrink-0 mt-1">
                                    <User className="h-3.5 w-3.5 text-muted-foreground" />
                                </div>
                            )}
                        </motion.div>
                    ))}

                    {/* Typing indicator */}
                    {isLoading && (
                        <motion.div
                            key="typing"
                            variants={typingVariants}
                            initial="initial"
                            animate="animate"
                            exit="exit"
                            className="flex gap-2.5"
                        >
                            <div className="h-7 w-7 rounded-full bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shrink-0">
                                <Bot className="h-3.5 w-3.5 text-white" />
                            </div>
                            <div className="chat-bubble-ai px-4 py-3 flex items-center gap-1.5">
                                <span className="h-2 w-2 rounded-full bg-muted-foreground animate-bounce [animation-delay:0ms]" />
                                <span className="h-2 w-2 rounded-full bg-muted-foreground animate-bounce [animation-delay:150ms]" />
                                <span className="h-2 w-2 rounded-full bg-muted-foreground animate-bounce [animation-delay:300ms]" />
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>

            {/* ── Lead Capture Bar ──────────────────────────────── */}
            <AnimatePresence>
                {showLeadCapture && !leadEmail && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        className="border-t border-border bg-card/80 backdrop-blur-sm overflow-hidden"
                    >
                        <div className="p-3 space-y-2">
                            <div className="flex items-center justify-between">
                                <p className="text-xs font-medium text-indigo-400">
                                    📧 Share your details for a personalised experience
                                </p>
                                <button
                                    onClick={() => setShowLeadCapture(false)}
                                    className="text-muted-foreground hover:text-foreground cursor-pointer"
                                >
                                    <X className="h-3.5 w-3.5" />
                                </button>
                            </div>
                            <div className="flex gap-2">
                                <input
                                    id="lead-capture-name"
                                    placeholder="Name"
                                    value={leadName}
                                    onChange={(e) => setLeadName(e.target.value)}
                                    className="flex-1 h-8 rounded-md border border-input bg-transparent px-2 text-xs placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
                                />
                                <input
                                    id="lead-capture-email"
                                    placeholder="Work email"
                                    value={leadEmail}
                                    onChange={(e) => setLeadEmail(e.target.value)}
                                    className="flex-1 h-8 rounded-md border border-input bg-transparent px-2 text-xs placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring"
                                />
                                <button
                                    onClick={() => {
                                        if (leadEmail.trim()) setShowLeadCapture(false);
                                    }}
                                    disabled={!leadEmail.trim()}
                                    className="h-8 px-3 rounded-md bg-primary text-primary-foreground text-xs font-medium disabled:opacity-50 cursor-pointer hover:opacity-90 transition-opacity"
                                >
                                    Save
                                </button>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ── Input Bar ─────────────────────────────────────── */}
            <div className="border-t border-border bg-card/80 backdrop-blur-sm p-3">
                <div className="flex items-center gap-2">
                    <input
                        ref={inputRef}
                        id="chat-input"
                        type="text"
                        placeholder="Type your message…"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        disabled={isLoading}
                        className="flex-1 h-10 rounded-xl border border-input bg-muted/50 px-4 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring transition-colors disabled:opacity-50"
                    />
                    <button
                        id="chat-send-button"
                        onClick={sendMessage}
                        disabled={!input.trim() || isLoading}
                        className="h-10 w-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center text-white disabled:opacity-40 cursor-pointer hover:opacity-90 active:scale-95 transition-all shadow-lg"
                    >
                        {isLoading ? (
                            <Loader2 className="h-4.5 w-4.5 animate-spin" />
                        ) : (
                            <Send className="h-4.5 w-4.5" />
                        )}
                    </button>
                </div>
                <p className="text-[10px] text-muted-foreground text-center mt-2">
                    Powered by <span className="font-semibold gradient-text">PagePilot</span> · AI Site Representative
                </p>
            </div>
        </div>
    );
}
