import Link from "next/link";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Activity } from "lucide-react";

type Session = {
  id: string;
  identifier: string;
  initials: string;
  lastMessage: string;
  time: string;
  score?: number;
};

const AVATAR_COLORS = [
  "bg-primary text-primary-foreground",
  "bg-blue-600 text-white",
  "bg-violet-600 text-white",
  "bg-emerald-600 text-white",
  "bg-amber-600 text-white",
];

type PulseStreamCardProps = { sitekickId: string; sessions: Session[] };

export function PulseStreamCard({ sitekickId, sessions }: PulseStreamCardProps) {
  return (
    <Card className="h-full flex flex-col min-h-0">
      <CardHeader className="flex flex-row items-center justify-between pb-2 shrink-0">
        <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground flex items-center gap-2">
          <Activity className="h-4 w-4 text-muted-foreground" />
          Pulse Stream
        </h3>
        <Badge className="text-xs font-normal bg-primary/20 text-primary border-primary/30">
          <span className="mr-1.5 h-1.5 w-1.5 rounded-full bg-primary" />
          ACTIVE
        </Badge>
      </CardHeader>
      <CardContent className="flex-1 flex flex-col min-h-0 space-y-2">
        <ul className="flex-1 min-h-0 overflow-y-auto space-y-0 pr-1">
          {sessions.map((s, i) => (
            <li key={s.id}>
              <Link
                href={`/dashboard/${sitekickId}/sessions/${s.id}`}
                className="flex items-center gap-3 py-2 px-2 -mx-2 rounded-md hover:bg-muted/60 transition-colors"
              >
                <Avatar className="h-8 w-8 shrink-0">
                  <AvatarFallback className={`text-xs font-medium ${AVATAR_COLORS[i % AVATAR_COLORS.length]}`}>
                    {s.initials}
                  </AvatarFallback>
                </Avatar>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-medium truncate">{s.identifier}</p>
                    {s.score !== undefined && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-primary/10 text-primary font-bold">
                        W:{s.score}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground truncate">{s.lastMessage}</p>
                </div>
                <span className="text-xs text-muted-foreground shrink-0">{s.time}</span>
              </Link>
            </li>
          ))}
        </ul>
        <Button variant="outline" size="sm" className="w-full mt-2">
          EXPAND VAULT
        </Button>
      </CardContent>
    </Card>
  );
}
