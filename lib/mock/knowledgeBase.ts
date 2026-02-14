export const MOCK_KB_SUMMARY = {
  totalSources: 142,
  tokensIndexed: "842.5k",
  lastSync: "2m AGO",
};

export const MOCK_KB_SOURCES = [
  { id: "1", path: "/pricing", tokens: "1,240", status: "READY" as const, enabled: true },
  { id: "2", path: "/documentation/v1", tokens: "8,421", status: "READY" as const, enabled: true },
  { id: "3", path: "/blog/ai-future", tokens: "--", status: "SYNCING" as const, enabled: true },
  { id: "4", path: "/legal/privacy", tokens: "422", status: "READY" as const, enabled: true },
];
