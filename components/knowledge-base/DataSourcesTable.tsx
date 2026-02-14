"use client";

import { useState } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Checkbox } from "@/components/ui/checkbox";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { FileText, Trash2 } from "lucide-react";

export type SourceRow = {
  id: string;
  path: string;
  tokens: string;
  status: "READY" | "SYNCING";
  enabled: boolean;
  wordCount?: number;
  createdAt?: string;
};

type DataSourcesTableProps = {
  sources: SourceRow[];
  onSourcesChange: (sources: SourceRow[]) => void;
};

export function DataSourcesTable({ sources, onSourcesChange }: DataSourcesTableProps) {
  const [local, setLocal] = useState(sources);

  const toggleEnabled = (id: string) => {
    const next = local.map((s) => (s.id === id ? { ...s, enabled: !s.enabled } : s));
    setLocal(next);
    onSourcesChange(next);
  };

  const remove = (id: string) => {
    const next = local.filter((s) => s.id !== id);
    setLocal(next);
    onSourcesChange(next);
  };

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Source Item</TableHead>
          <TableHead>Tokens</TableHead>
          <TableHead>Words</TableHead>
          <TableHead>Scraped At</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Action</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {local.map((row) => (
          <TableRow key={row.id}>
            <TableCell>
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-muted-foreground" />
                <span className="font-mono text-sm">{row.path}</span>
              </div>
            </TableCell>
            <TableCell className="text-muted-foreground">{row.tokens}</TableCell>
            <TableCell className="text-muted-foreground">{row.wordCount || "--"}</TableCell>
            <TableCell className="text-muted-foreground">
              {row.createdAt ? new Date(row.createdAt).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' }) : "Just now"}
            </TableCell>
            <TableCell>
              <Badge
                variant={row.status === "READY" ? "default" : "secondary"}
                className={
                  row.status === "READY"
                    ? "bg-primary/20 text-primary border-0"
                    : "bg-blue-500/20 text-blue-400 border-0"
                }
              >
                {row.status === "READY" && <span className="mr-1 h-1.5 w-1.5 rounded-full bg-primary" />}
                {row.status === "SYNCING" && <span className="mr-1 h-1.5 w-1.5 rounded-full bg-blue-400" />}
                {row.status}
              </Badge>
            </TableCell>
            <TableCell className="text-right">
              <div className="flex items-center justify-end gap-2">
                <Checkbox
                  checked={row.enabled}
                  onCheckedChange={() => toggleEnabled(row.id)}
                />
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 text-muted-foreground hover:text-destructive"
                  onClick={() => remove(row.id)}
                  aria-label="Remove"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="icon" className="h-8 w-8" aria-label="View">
                  <FileText className="h-4 w-4" />
                </Button>
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
