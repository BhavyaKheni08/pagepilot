export const MOCK_EMBED_SCRIPT = `<script src="https://neural.cmd/v1/init.js"></script>`;

/** Dashboard mock data — values match Dashboard-Update-Plan screenshot spec. */
export const MOCK_SYSTEM_VITALITY = {
  totalChats: 1204,
  totalChatsChange: "+12%",
  leadsCaptured: 86,
  leadsChange: "+5%",
  tokensUsed: 450000,
  tokensLimit: 1000000,
};

export const MOCK_NEURAL_PATHS = [
  { path: "/pricing", tokens: "1.2k", status: "READY" as const, updated: "2m ago" },
  { path: "/docs/api-v2", tokens: "--", status: "PROCESSING" as const, progress: 60 },
  { path: "/blog/ai-future", tokens: "--", status: "WAITING" as const, updated: "--" },
];

export const MOCK_PULSE_SESSIONS = [
  { id: "7429", identifier: "alex@acme.com", initials: "AL", lastMessage: "Pricing inquiry", time: "2m" },
  { id: "7428", identifier: "Visitor_x90", initials: "V9", lastMessage: "Browsing integrations", time: "5m" },
  { id: "7427", identifier: "Visitor_x82", initials: "V8", lastMessage: "API Docs access", time: "12m" },
];

export const MOCK_CHAT_MESSAGES = [
  { role: "bot" as const, text: "System initialized. I'm ready to answer questions based on your data sources." },
  { role: "user" as const, text: "How do I set up webhooks?" },
];
