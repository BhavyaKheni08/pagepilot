"use client";

import { useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Code2, Copy } from "lucide-react";

type DeploymentCardProps = { sitekickId: string; embedScript: string };

export function DeploymentCard({ sitekickId, embedScript }: DeploymentCardProps) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(embedScript);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <h3 className="text-sm font-medium uppercase tracking-wider text-muted-foreground flex items-center gap-2">
          <Code2 className="h-4 w-4" />
          Deployment
        </h3>
        <Link
          href="#"
          className="text-xs text-primary hover:underline"
        >
          DOCS
        </Link>
      </CardHeader>
      <CardContent className="space-y-4">
        <pre className="rounded-lg border bg-zinc-900 text-zinc-100 font-mono p-3 text-xs overflow-x-auto">
          <code>{embedScript}</code>
        </pre>
        <Button variant="secondary" size="sm" className="gap-2 w-full sm:w-auto" onClick={handleCopy}>
          <Copy className="h-4 w-4" />
          {copied ? "Copied!" : "Copy"}
        </Button>
      </CardContent>
    </Card>
  );
}
