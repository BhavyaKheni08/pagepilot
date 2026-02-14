export const MOCK_SESSION = {
  id: "7429",
  visitorEmail: "alex@acme.com",
  visitorInitials: "AL",
  conversationId: "7429",
  status: "ONGOING",
  intelligence: {
    browserOs: "Chrome v121.0 • macOS Sonoma",
    ipAddress: "192.168.4.122",
    location: "San Francisco, CA (US)",
    lastActive: "Just now",
  },
  pageJourney: [
    { time: "14:18", path: "/home" },
    { time: "14:19", path: "/docs/getting-started" },
    { time: "14:21", path: "/docs/api-reference" },
    { time: "14:22", path: "/pricing", current: true },
  ],
  messages: [
    { sender: "ALEX_V", timestamp: "14:22:04", text: "Hey there, I'm looking at your API for our integration team.", role: "user" as const },
    { sender: "NEURAL_AGENT_V4", timestamp: "14:22:06", text: "Thanks for reaching out. I can help with Dynamic Build Automation and related docs. What would you like to know?", role: "agent" as const },
    { sender: "ALEX_V", timestamp: "14:23:45", text: "Team is small. Can you show me the pricing for the Pro plan?", role: "user" as const },
    { sender: "NEURAL_AGENT_V4", timestamp: "14:23:48", text: "Sure. The Pro plan is $2,400/month with the following included:\n■ 99.99% SLA guarantee\n• Zero-downtime deployment for production at scale\n■ Custom VPC integration", role: "agent" as const },
  ],
};
