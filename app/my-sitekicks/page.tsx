import Link from "next/link";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { getSources, hasApiConfig } from "@/lib/api/client";

function sourceUrlToSitekickId(sourceUrl: string): string {
  try {
    const u = new URL(sourceUrl);
    const host = u.hostname.replace(/^www\./, "");
    return "sk-" + host.replace(/\./g, "-");
  } catch {
    return "sk-unknown";
  }
}

function sourceUrlToDomain(sourceUrl: string): string {
  try {
    const u = new URL(sourceUrl);
    return u.hostname.replace(/^www\./, "");
  } catch {
    return sourceUrl;
  }
}

export default async function MySitekicksPage() {
  let items: { id: string; domain: string; chunkCount: number }[] = [];

  if (hasApiConfig()) {
    try {
      const { sources } = await getSources();

      const itemsMap = new Map<string, { id: string; domain: string; chunkCount: number }>();

      for (const s of sources) {
        const id = sourceUrlToSitekickId(s.source_url);

        if (itemsMap.has(id)) {
          const existing = itemsMap.get(id)!;
          existing.chunkCount += s.chunk_count;
        } else {
          itemsMap.set(id, {
            id,
            domain: sourceUrlToDomain(s.source_url),
            chunkCount: s.chunk_count,
          });
        }
      }

      items = Array.from(itemsMap.values());
    } catch {
      items = [];
    }
  }

  return (
    <div className="py-8 px-4">
      <h1 className="text-2xl font-bold mb-6">My Sitekicks</h1>
      <div className="grid gap-4 md:grid-cols-2">
        {items.length === 0 ? (
          <p className="text-muted-foreground col-span-2">
            No sitekicks yet. Create one from the homepage to scrape and index a URL.
          </p>
        ) : (
          items.map((s) => (
            <Link key={s.id} href={`/dashboard/${s.id}`}>
              <Card className="hover:border-primary/50 transition-colors cursor-pointer">
                <CardHeader className="pb-2">
                  <h3 className="font-medium">{s.domain}</h3>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">
                    {s.chunkCount} chunks indexed
                  </p>
                </CardContent>
              </Card>
            </Link>
          ))
        )}
      </div>
    </div>
  );
}
