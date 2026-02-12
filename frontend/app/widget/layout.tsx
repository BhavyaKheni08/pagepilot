import type { Metadata } from "next";

export const metadata: Metadata = {
    title: "PagePilot Chat",
    description: "AI-powered site assistant chat widget.",
};

export default function WidgetLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return <>{children}</>;
}
