import Link from "next/link";
import { ExpandedChatView } from "@/components/sessions/ExpandedChatView";
import { MOCK_SESSION } from "@/lib/mock/sessions";
import { getSession } from "@/lib/api/client";
import { notFound } from "next/navigation";

export default async function SessionPage({
  params,
}: {
  params: Promise<{ sitekickId: string; sessionId: string }>;
}) {
  const { sitekickId, sessionId } = await params;

  let session: any = null;

  if (sessionId.startsWith("sess_")) {
    session = await getSession(sessionId);
  }

  // Fallback to mock session if not found or session ID doesn't match our pattern
  if (!session) {
    if (sessionId === MOCK_SESSION.id) {
      session = MOCK_SESSION;
    } else {
      // Return 404 if it's not a real session and not our main mock
      return notFound();
    }
  }

  return (
    <ExpandedChatView
      sitekickId={sitekickId}
      sessionId={sessionId}
      visitorEmail={session.visitorEmail || "visitor@sitekick.io"}
      visitorInitials={session.initials || "VI"}
      conversationId={sessionId}
      status={session.status || "ACTIVE"}
      intelligence={session.intelligence || {
        browserOs: "Unknown",
        ipAddress: "0.0.0.0",
        location: "Unknown",
        lastActive: "Unknown"
      }}
      pageJourney={session.pageJourney || []}
      messages={session.messages || []}
    />
  );
}
