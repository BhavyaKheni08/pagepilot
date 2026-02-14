type DomainBarProps = { domain: string };

export function DomainBar({ domain }: DomainBarProps) {
  return (
    <div className="px-4 py-3">
      <p className="text-lg font-bold text-foreground tracking-tight">
        {domain}
      </p>
    </div>
  );
}
