import { DomainBar } from "@/components/dashboard/DomainBar";
import { SystemVitalityCard } from "@/components/dashboard/SystemVitalityCard";
import { DeploymentCard } from "@/components/dashboard/DeploymentCard";
import { NeuralStateCard } from "@/components/dashboard/NeuralStateCard";
import { PulseStreamCard } from "@/components/dashboard/PulseStreamCard";
import { SitekickChatCard } from "@/components/dashboard/SitekickChatCard";
import {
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

function generateEmbedScript(sitekickId: string) {
  const apiUrl = process.env.NEXT_PUBLIC_SITEKICK_API || "http://localhost:8000";
  // The loader is at /static/sitekick-loader.js
  const loaderUrl = `${apiUrl}/static/sitekick-loader.js`;

  return `<script 
  src="${loaderUrl}" 
  data-site-id="${sitekickId}" 
  data-api-key="replace-with-your-api-key"
></script>`;
}

export default async function DashboardPage({
  params,
}: {
  params: Promise<{ sitekickId: string }>;
}) {
  const { sitekickId } = await params;
  const domain = domainFromId(sitekickId);
  const sourceUrl = sitekickIdToSourceUrl(sitekickId);
  const embedScript = generateEmbedScript(sitekickId);

  let neuralPaths: any[] = [];
  let chunkCount = 0;
  let actualSourceUrl = sourceUrl;

  if (hasApiConfig()) {
    try {
      const { sources } = await getSources();
      const filteredSources = sources.filter((s: any) => {
        const urlMatch = s.source_url.replace(/^https?:\/\//, "").replace(/^www\./, "").startsWith(domain);
        return urlMatch;
      });

      neuralPaths = filteredSources.map((s: any) => {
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

      const totalChunksAcrossSources = filteredSources.reduce((sum: number, s: any) => sum + (s.chunk_count || 0), 0);

      const match = filteredSources.find(
        (s: any) =>
          s.source_url === sourceUrl ||
          s.source_url === `https://www.${domain}` ||
          s.source_url.replace(/^https?:\/\//, "").replace(/^www\./, "") === domain
      );

      if (match) {
        chunkCount = totalChunksAcrossSources;
        actualSourceUrl = match.source_url;
      } else {
        chunkCount = totalChunksAcrossSources;
      }
    } catch (err) {
      console.error("Failed to load sources:", err);
      chunkCount = 0;
    }
  }

  let pulseSessions = MOCK_PULSE_SESSIONS;
  let totalSessionCount = 0;
  if (hasApiConfig()) {
    try {
      const realSessions = await getSessions();
      totalSessionCount = realSessions.length;
      if (realSessions.length > 0) {
        pulseSessions = realSessions;
      }
    } catch (err) {
      console.error("Failed to load sessions:", err);
    }
  }

  const vitality = {
    totalChats: totalSessionCount || pulseSessions.length,
    totalChatsChange: "",
    leadsCaptured: 0,
    leadsChange: "",
    tokensUsed: chunkCount * 500,
    tokensLimit: 1_000_000,
  };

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
            <DeploymentCard sitekickId={sitekickId} embedScript={embedScript} />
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
