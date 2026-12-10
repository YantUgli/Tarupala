import { cn } from "@/lib/utils";

/** First-load placeholder: plain grey blocks, no pulsing animation (D04 4.0, RR11). */
export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("rounded-md bg-muted", className)} />;
}

/** Page-sized skeleton used while the session or a screen loads. */
export function PageSkeleton({ label = "Memuat…" }: { label?: string }) {
  return (
    <div role="status" aria-label={label} className="space-y-4">
      <Skeleton className="h-8 w-48" />
      <Skeleton className="h-28 w-full" />
      <Skeleton className="h-28 w-full" />
      <span className="sr-only">{label}</span>
    </div>
  );
}
