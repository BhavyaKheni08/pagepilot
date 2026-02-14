import { KnowledgeBaseView } from "@/components/knowledge-base/KnowledgeBaseView";
import type { SourceRow } from "@/components/knowledge-base/DataSourcesTable";
import { getSources, hasApiConfig } from "@/lib/api/client";

export default async function KnowledgeBasePage({
  params,
}: {
  params: Promise<{ sitekickId: string }>;
}) {
  const { sitekickId } = await params;

  let totalSources = 0;
  let tokensIndexed = "0";
  let lastSync = "—";
  let sources: SourceRow[] = [];

  if (hasApiConfig()) {
    try {
      const data = await getSources();
      totalSources = data.total;
      const totalChunks = data.sources.reduce((sum, s) => sum + s.chunk_count, 0);
      tokensIndexed = totalChunks >= 1000 ? `${(totalChunks / 1000).toFixed(1)}k` : String(totalChunks);
      sources = data.sources.map((s, i) => ({
        id: String(i + 1),
        path: s.source_url,
        tokens: String(s.chunk_count),
        wordCount: s.word_count,
        createdAt: s.created_at,
        status: "READY" as const,
        enabled: true,
      }));
    } catch {
      sources = [];
    }
  }

  return (
    <KnowledgeBaseView
      sitekickId={sitekickId}
      totalSources={totalSources}
      tokensIndexed={tokensIndexed}
      lastSync={lastSync}
      sources={sources}
    />
  );
}
