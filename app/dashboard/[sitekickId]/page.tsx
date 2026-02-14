import { DomainBar } from "@/components/dashboard/DomainBar";
import { SystemVitalityCard } from "@/components/dashboard/SystemVitalityCard";
import { DeploymentCard } from "@/components/dashboard/DeploymentCard";
import { NeuralStateCard } from "@/components/dashboard/NeuralStateCard";
import { PulseStreamCard } from "@/components/dashboard/PulseStreamCard";
import { SitekickChatCard } from "@/components/dashboard/SitekickChatCard";
import {
  MOCK_EMBED_SCRIPT,
  MOCK_NEURAL_PATHS,
  MOCK_PULSE_SESSIONS,
} from "@/lib/mock/dashboard";
import { getSessions, getSources, hasApiConfig } from "@/lib/api/client";

function domainFromId(sitekickId: string): string {
  const raw = sitekickId.replace(/^sk-/, "").replace(/-/g, ".");
  return raw || "your-domain.com";
}

function sitekickIdToSourceUrl(sitekickId: string): string {
  const domain = domainFromId(sitekickId);
  return `https://${domain}`;
}

export default async function DashboardPage({
  params,
}: {
  params: Promise<{ sitekickId: string }>;
}) {
  const { sitekickId } = await params;
  const domain = domainFromId(sitekickId);
  const sourceUrl = sitekickIdToSourceUrl(sitekickId);

  let neuralPaths: any[] = [];
  let chunkCount = 0;
  let actualSourceUrl = sourceUrl;
  if (hasApiConfig()) {
    try {
      const { sources } = await getSources();
      // Filter sources for this domain
      neuralPaths = sources
        .filter((s) => {
          const urlMatch = s.source_url.replace(/^https?:\/\//, "").replace(/^www\./, "").startsWith(domain);
          return urlMatch;
        })
        .map((s) => {
          // Extract path from URL
          let path = "/";
          try {
            const urlObj = new URL(s.source_url);
            path = urlObj.pathname + urlObj.search;
          } catch {
            path = s.source_url;
          }

          return {
            path,
            fullUrl: s.source_url,
            tokens: `${(s.chunk_count * 0.5).toFixed(1)}k`,
            wordCount: s.word_count,
            status: "READY" as const,
            updated: s.created_at ? new Date(s.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "Just now",
          };
        });

      const match = sources.find(
        (s) =>
          s.source_url === sourceUrl ||
          s.source_url === `https://www.${domain}` ||
          s.source_url.replace(/^https?:\/\//, "").replace(/^www\./, "") === domain
      );
      if (match) {
        chunkCount = match.chunk_count;
        // Use the actual URL from the DB to ensure exact match in retriever
        actualSourceUrl = match.source_url;
      }
    } catch {
      chunkCount = 0;
    }
  }

  const vitality = {
    totalChats: chunkCount,
    totalChatsChange: "",
    leadsCaptured: 0,
    leadsChange: "",
    tokensUsed: Math.min(chunkCount * 500, 1_000_000),
    tokensLimit: 1_000_000,
  };

  let pulseSessions = MOCK_PULSE_SESSIONS;
  if (hasApiConfig()) {
    try {
      const realSessions = await getSessions();
      if (realSessions.length > 0) {
        pulseSessions = realSessions;
      }
    } catch {
      // Fallback to mock
    }
  }

  return (
    <div className="flex flex-col min-h-0">
      <DomainBar domain={domain} />
      <div className="flex-1 py-6 px-4">
        <div className="grid gap-4 grid-cols-1 lg:grid-cols-3">
          <div className="lg:col-span-2 h-full min-h-0 flex flex-col">
            <SystemVitalityCard
              totalChats={vitality.totalChats}
              totalChatsChange={vitality.totalChatsChange}
              leadsCaptured={vitality.leadsCaptured}
              leadsChange={vitality.leadsChange}
              tokensUsed={vitality.tokensUsed}
              tokensLimit={vitality.tokensLimit}
            />
          </div>
          <div className="lg:col-span-1">
            <DeploymentCard sitekickId={sitekickId} embedScript={MOCK_EMBED_SCRIPT} />
          </div>
          <div className="lg:col-span-1 h-full flex flex-col min-h-0">
            <NeuralStateCard paths={neuralPaths.length > 0 ? neuralPaths : (hasApiConfig() ? [] : MOCK_NEURAL_PATHS)} />
          </div>
          <div className="lg:col-span-1 h-full flex flex-col min-h-0">
            <PulseStreamCard sitekickId={sitekickId} sessions={pulseSessions} />
          </div>
          <div className="lg:col-span-1 h-full flex flex-col min-h-0">
            <SitekickChatCard sitekickId={sitekickId} sourceUrl={actualSourceUrl} />
          </div>
        </div>
      </div>
    </div>
  );
}
