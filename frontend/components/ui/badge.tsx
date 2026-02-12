import * as React from "react";
import { cn } from "@/lib/utils";

const Badge = React.forwardRef<
    HTMLSpanElement,
    React.HTMLAttributes<HTMLSpanElement> & {
        variant?: "default" | "success" | "warning" | "destructive" | "outline";
    }
>(({ className, variant = "default", ...props }, ref) => {
    const variants: Record<string, string> = {
        default: "bg-[var(--primary)] text-[var(--primary-foreground)]",
        success: "bg-emerald-500/15 text-emerald-600 border-emerald-500/20",
        warning: "bg-amber-500/15 text-amber-600 border-amber-500/20",
        destructive: "bg-red-500/15 text-red-600 border-red-500/20",
        outline: "border border-[var(--border)] text-[var(--muted-foreground)]",
    };

    return (
        <span
            ref={ref}
            className={cn(
                "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors",
                variants[variant],
                className
            )}
            {...props}
        />
    );
});
Badge.displayName = "Badge";

export { Badge };
