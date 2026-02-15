"use client";

import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Plus, Brain, Settings2 } from "lucide-react";
import { toast } from "sonner";
import {
  InjectDataSourceModal,
  type InjectDataPayload,
} from "@/components/inject-data-source/InjectDataSourceModal";
import { useState, useEffect } from "react";
import { createSource } from "@/lib/api/client";
import { useRouter } from "next/navigation";

type PathItem = {
  path: string;
  tokens: string;
  status: "READY" | "PROCESSING" | "WAITING";
  updated?: string;
  progress?: number;
  fullUrl?: string;
  wordCount?: number;
};

type NeuralStateCardProps = { paths: PathItem[] };

export function NeuralStateCard({ paths: initialPaths }: NeuralStateCardProps) {
  const [injectOpen, setInjectOpen] = useState(false);
  const [paths, setPaths] = useState<PathItem[]>(initialPaths);
  const router = useRouter();

  // Sync with props if they change (e.g. on navigation or page refresh)
  useEffect(() => {
    setPaths(initialPaths);
  }, [initialPaths]);

  const handleInjectData = async (data: InjectDataPayload) => {
    // Only handling URLs for now
    const incoming = data.urls.map(url => {
      let path = url;
      try {
        const urlObj = new URL(url);
        path = urlObj.pathname + urlObj.search;
        if (path === "") path = "/";
      } catch { }

      return {
        path,
        fullUrl: url,
        tokens: "--",
        status: "PROCESSING" as const,
        progress: 10,
        updated: "Just now"
      };
    });

    // Add incoming items to the top
    setPaths(prev => [...incoming, ...prev]);

    // Process each URL
    for (const item of incoming) {
      try {
        setPaths(prev => prev.map(p => p.fullUrl === item.fullUrl ? { ...p, progress: 40 } : p));

        const res = await createSource(item.fullUrl);

        setPaths(prev => prev.map(p =>
          p.fullUrl === item.fullUrl ? {
            ...p,
            status: "READY",
            tokens: `${(res.chunks * 0.5).toFixed(1)}k`,
            progress: 100,
            updated: "Just now"
          } : p
        ));

        toast.success(`Ingested: ${item.path}`);
      } catch (err: any) {
        console.error(err);
        toast.error(`Failed to inject ${item.path}: ${err.message}`);
        // Remove or mark as failed
        setPaths(prev => prev.map(p =>
          p.fullUrl === item.fullUrl ? { ...p, status: "WAITING", updated: "Failed" } : p
        ));
      }
    }

    // Refresh the dashboard data
    router.refresh();
  };

  return (
    <>
      <Card className="h-full flex flex-col min-h-0">
        <CardHeader className="flex flex-row items-center justify-between pb-2 shrink-0">
          <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground flex items-center gap-2">
            <Brain className="h-4 w-4 text-muted-foreground" />
            Neural State
          </h3>
          <button
            type="button"
            className="rounded-md p-1 text-muted-foreground hover:text-foreground hover:bg-muted/50"
            aria-label="Neural state settings"
            onClick={() => window.location.href = window.location.pathname + '/knowledge-base'}
          >
            <Settings2 className="h-4 w-4" />
          </button>
        </CardHeader>
        <CardContent className="flex-1 flex flex-col min-h-0 space-y-3">
          <ul className="flex-1 min-h-0 overflow-y-auto space-y-2 pr-1">
            {paths.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-4 space-y-2 opacity-60">
                <Brain className="h-8 w-8 text-muted-foreground/50" />
                <p className="text-xs">No pages indexed for this domain yet.</p>
                <p className="text-[10px] text-muted-foreground">Click below to inject your first data source.</p>
              </div>
            ) : (
              paths.map((p, idx) => (
                <li
                  key={`${p.path}-${idx}`}
                  className="flex flex-col gap-1 text-sm py-2 border-b border-border/50 last:border-0"
                >
                  <div className="flex items-center justify-between gap-2 min-h-[1.5rem]">
                    <div className="flex-1 min-w-0 flex flex-col">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-foreground truncate" title={p.fullUrl}>{p.path}</span>
                        {p.wordCount != null && (
                          <span className="text-[10px] bg-muted px-1 rounded text-muted-foreground uppercase">
                            {p.wordCount} words
                          </span>
                        )}
                      </div>
                      <span className="text-[10px] text-muted-foreground shrink-0 flex items-center gap-1">
                        {p.status === "WAITING" ? "Pending crawl" : p.tokens !== "--" ? `${p.tokens} tokens` : ""}
                        {p.fullUrl && <span className="opacity-50 truncate max-w-[150px]">• {p.fullUrl}</span>}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {p.status === "PROCESSING" && p.progress != null && (
                        <Progress value={p.progress} className="h-1.5 w-14" />
                      )}
                      <Badge
                        variant="secondary"
                        className={
                          p.status === "READY"
                            ? "bg-emerald-500/20 text-emerald-400 border-0 gap-1 px-2"
                            : p.status === "PROCESSING"
                              ? "bg-teal-500/20 text-teal-400 border-0 gap-1 px-2"
                              : "gap-1 px-2"
                        }
                      >
                        {p.status === "READY" && <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />}
                        {p.status === "PROCESSING" && (
                          <span className="h-1.5 w-1.5 rounded-full bg-teal-400 animate-pulse" />
                        )}
                        {p.status}
                      </Badge>
                      <span className="text-xs text-muted-foreground w-12 text-right tabular-nums shrink-0">
                        {p.status === "WAITING" ? "--" : (p.updated ?? "--")}
                      </span>
                    </div>
                  </div>
                </li>
              ))
            )}
          </ul>
          <Button
            variant="outline"
            size="sm"
            className="w-full gap-2 border-primary/50 text-cyan-400 hover:text-cyan-300 transition-colors"
            onClick={() => setInjectOpen(true)}
          >
            <Plus className="h-4 w-4" />
            Inject Data Source
          </Button>
        </CardContent>
      </Card>
      <InjectDataSourceModal
        open={injectOpen}
        onOpenChange={setInjectOpen}
        onSubmit={handleInjectData}
      />
    </>
  );
}
