/**
 * Sitekick RAG API client for Sitekick.
 * Set NEXT_PUBLIC_SITEKICK_API (e.g. http://localhost:8000) in .env.local.
 */

const getBaseUrl = (): string => {
  const url = process.env.NEXT_PUBLIC_SITEKICK_API;
  if (!url) return "";
  return url.replace(/\/$/, "");
};

export type SourceItem = {
  source_url: string;
  chunk_count: number;
  word_count?: number;
  created_at?: string;
};

export type ListSourcesResponse = {
  sources: SourceItem[];
  total: number;
};

export type CreateSourceResponse = {
  source_url: string;
  chunks: number;
  visual_chunks?: number;
  word_count?: number;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type AskResponse = {
  answer: string;
};

export type ProviderResponse = {
  provider: string;
  model: string;
  display: string;
};

async function fetchApi<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const base = getBaseUrl();
  if (!base) {
    throw new Error("NEXT_PUBLIC_SITEKICK_API is not set");
  }
  const res = await fetch(`${base}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `API error ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function getSources(): Promise<ListSourcesResponse> {
  return fetchApi<ListSourcesResponse>("/sources");
}

export async function createSource(
  url: string,
  force = false
): Promise<CreateSourceResponse> {
  return fetchApi<CreateSourceResponse>("/sources", {
    method: "POST",
    body: JSON.stringify({ url, force }),
  });
}

export async function ask(
  sourceUrl: string,
  question: string,
  chatHistory?: ChatMessage[],
  sessionId?: string
): Promise<AskResponse> {
  // Map to the new standardized multi-agent endpoint
  const res = await fetchApi<any>("/chat", {
    method: "POST",
    body: JSON.stringify({
      user_message: question,
      session_id: sessionId ?? "default",
    }),
  });

  return {
    answer: res.response
  };
}

export async function getProvider(): Promise<ProviderResponse> {
  return fetchApi<ProviderResponse>("/provider");
}

export async function clearCollection(): Promise<{ ok: boolean; message: string }> {
  return fetchApi<{ ok: boolean; message: string }>("/collection", {
    method: "DELETE",
  });
}

export type Session = {
  id: string;
  identifier: string;
  initials: string;
  lastMessage: string;
  time: string;
  score?: number;
  visitorEmail?: string;
  status?: string;
  intelligence?: {
    browserOs: string;
    ipAddress: string;
    location: string;
    lastActive: string;
  };
  pageJourney?: { time: string; path: string; current?: boolean }[];
  messages?: { sender: string; timestamp: string; text: string; role: "user" | "agent" }[];
};

export async function getSessions(): Promise<Session[]> {
  try {
    return await fetchApi<Session[]>("/chat/sessions");
  } catch {
    return [];
  }
}

export async function getSession(sessionId: string): Promise<Session | null> {
  try {
    return await fetchApi<Session>(`/chat/sessions/${sessionId}`);
  } catch {
    return null;
  }
}

export function hasApiConfig(): boolean {
  return Boolean(getBaseUrl());
}
