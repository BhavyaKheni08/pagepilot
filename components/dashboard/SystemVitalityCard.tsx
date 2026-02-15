import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Satellite } from "lucide-react";

type SystemVitalityCardProps = {
  totalChats: number;
  totalChatsChange: string;
  leadsCaptured: number;
  leadsChange: string;
  tokensUsed: number;
  tokensLimit: number;
};

export function SystemVitalityCard({
  totalChats,
  totalChatsChange,
  leadsCaptured,
  leadsChange,
  tokensUsed,
  tokensLimit,
}: SystemVitalityCardProps) {
  const tokenPct = Math.round((tokensUsed / tokensLimit) * 100);
  const tokensUsedK = (tokensUsed / 1000).toFixed(1);
  const tokensLimitM = (tokensLimit / 1_000_000).toFixed(0);

  return (
    <Card className="h-full flex flex-col min-h-0">
      <CardHeader className="flex flex-row items-center justify-between pb-2 shrink-0">
        <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground flex items-center gap-2">
          <Satellite className="h-4 w-4 text-muted-foreground" />
          System Vitality
        </h3>
        <Badge className="text-xs font-normal bg-primary/20 text-primary border-primary/30">
          REALTIME
        </Badge>
      </CardHeader>
      <CardContent className="space-y-0 flex-1 min-h-0 flex flex-col justify-center">
        <div className="grid grid-cols-3 gap-6">
          {/* Total Chats */}
          <div className="space-y-1">
            <p className="text-xs uppercase tracking-wider text-muted-foreground">
              Total Chats
            </p>
            <p className="text-2xl font-bold">{totalChats.toLocaleString()}</p>
            <p className="text-xs text-primary">{totalChatsChange}</p>
          </div>
          {/* Leads Captured */}
          <div className="space-y-1">
            <p className="text-xs uppercase tracking-wider text-muted-foreground">
              Leads Captured
            </p>
            <p className="text-2xl font-bold">{leadsCaptured}</p>
            <p className="text-xs text-primary">{leadsChange}</p>
          </div>
          {/* Tokens Used */}
          <div className="space-y-1">
            <p className="text-xs uppercase tracking-wider text-muted-foreground">
              Tokens Used
            </p>
            <p className="text-2xl font-bold">
              {tokensUsedK}k / {tokensLimitM}M
            </p>
            <Progress value={tokenPct} className="h-2" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
