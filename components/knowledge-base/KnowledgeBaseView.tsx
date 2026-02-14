"use client";

import Link from "next/link";
import { Brain, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { DataSourcesTable, type SourceRow } from "@/components/knowledge-base/DataSourcesTable";

type KnowledgeBaseViewProps = {
  sitekickId: string;
  totalSources: number;
  tokensIndexed: string;
  lastSync: string;
  sources: SourceRow[];
};

export function KnowledgeBaseView({
  sitekickId,
  totalSources,
  tokensIndexed,
  lastSync,
  sources: initialSources,
}: KnowledgeBaseViewProps) {
  const handleSourcesChange = (_: SourceRow[]) => {
    // Mock: could persist or toast
  };

  return (
    <div className="py-8 px-4">
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold">
            <Brain className="h-6 w-6 text-primary" />
            Knowledge Base
          </h1>
          <p className="text-sm text-muted-foreground mt-1">SYSTEM.NEURAL_MANAGER V2.5.0</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm">
            RE-CRAWL DOMAIN
          </Button>
          <Button variant="ghost" size="icon" asChild>
            <Link href={`/dashboard/${sitekickId}`}>
              <X className="h-4 w-4" />
            </Link>
          </Button>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-4 mb-6">
        <Card>
          <CardContent className="pt-4">
            <p className="text-2xl font-bold">{totalSources}</p>
            <p className="text-xs text-muted-foreground">TOTAL SOURCES</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4">
            <p className="text-2xl font-bold text-primary">{tokensIndexed}</p>
            <p className="text-xs text-muted-foreground">TOKENS INDEXED</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4">
            <p className="text-2xl font-bold">{lastSync}</p>
            <p className="text-xs text-muted-foreground">LAST SYNC</p>
          </CardContent>
        </Card>
      </div>
      <Card>
        <CardContent className="p-0">
          <DataSourcesTable sources={initialSources} onSourcesChange={handleSourcesChange} />
        </CardContent>
      </Card>
      <div className="flex justify-end gap-2 mt-6">
        <Button variant="outline" asChild>
          <Link href={`/dashboard/${sitekickId}`}>CANCEL</Link>
        </Button>
        <Button asChild>
          <Link href={`/dashboard/${sitekickId}`}>Save</Link>
        </Button>
      </div>
    </div>
  );
}
