import { ScrollArea } from "@/components/ui/scroll-area";

type Message = { sender: string; timestamp: string; text: string; role: "user" | "agent" };

type SessionMessageListProps = { messages: Message[] };

export function SessionMessageList({ messages }: SessionMessageListProps) {
  return (
    <ScrollArea className="flex-1 pr-4">
      <div className="space-y-4 py-4">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            {m.role === "agent" && (
              <div className="shrink-0 text-xs text-muted-foreground w-32 pt-1">
                {m.sender} ({m.timestamp})
              </div>
            )}
            <div
              className={`rounded-lg px-4 py-3 max-w-[75%] text-sm whitespace-pre-wrap ${
                m.role === "user"
                  ? "bg-muted text-foreground"
                  : "bg-primary/20 text-foreground border border-primary/30"
              }`}
            >
              {m.text}
            </div>
            {m.role === "user" && (
              <div className="shrink-0 text-xs text-muted-foreground w-24 text-left pt-1">
                {m.sender} ({m.timestamp})
              </div>
            )}
          </div>
        ))}
      </div>
    </ScrollArea>
  );
}
