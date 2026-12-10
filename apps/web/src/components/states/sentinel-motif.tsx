import { cn } from "@/lib/utils";

/**
 * The sentinel pattern (rings with a dot, D06). Uses currentColor: accent-sprout only on
 * primary surfaces (K44), border/muted-foreground on light ones.
 */
export function SentinelMotif({ className, count = 3 }: { className?: string; count?: number }) {
  const gap = 28;
  return (
    <svg aria-hidden className={cn("shrink-0", className)} width={count * gap} height={36} viewBox={`0 0 ${count * gap} 36`} fill="none">
      {Array.from({ length: count }, (_, i) => {
        const cx = 14 + i * gap;
        const cy = i % 2 ? 24 : 12;
        return (
          <g key={i} stroke="currentColor" strokeWidth={2}>
            <circle cx={cx} cy={cy} r={9} />
            <circle cx={cx} cy={cy} r={2.5} fill="currentColor" />
          </g>
        );
      })}
    </svg>
  );
}
