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

/**
 * Brandsheet Slide 10 — Pola Sentinel (dots representing palms + concentric rings marking
 * sentinel monitoring points). Strictly for primary brand surfaces (K44: accent-sprout on primary).
 */
export function SentinelFieldPattern({ className }: { className?: string }) {
  const cols = 7;
  const rows = 8;
  const step = 64;
  return (
    <svg
      aria-hidden
      viewBox={`0 0 ${cols * step} ${rows * step}`}
      fill="none"
      className={cn("pointer-events-none select-none", className)}
    >
      {Array.from({ length: rows }, (_, r) =>
        Array.from({ length: cols }, (_, c) => {
          const cx = 32 + c * step;
          const cy = 32 + r * step;
          const isSentinel = (r + c) % 5 === 0 || (r === 2 && c === 5) || (r === 5 && c === 1);
          return (
            <g key={`${r}-${c}`}>
              <circle
                cx={cx}
                cy={cy}
                r={isSentinel ? 4.5 : 3}
                fill={isSentinel ? "var(--accent-sprout)" : "var(--primary-raised)"}
                opacity={isSentinel ? 0.48 : 0.65}
              />
              {isSentinel && (
                <circle
                  cx={cx}
                  cy={cy}
                  r={15}
                  stroke="var(--accent-sprout)"
                  strokeWidth={2}
                  opacity={0.34}
                />
              )}
            </g>
          );
        }),
      )}
    </svg>
  );
}

/**
 * Brandsheet Slide 10 — Lengkung Pelindung (concentric protective arcs, mirroring the
 * canopy arc in the Tarupala emblem). Uses palette B primary-raised + accent-sprout.
 */
export function ProtectiveArcMotif({ className }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 420 140" fill="none" className={cn("pointer-events-none select-none", className)}>
      <path
        d="M12 136C72 34 152 8 210 8C268 8 348 34 408 136C340 62 272 38 210 38C148 38 80 62 12 136Z"
        fill="var(--primary-raised)"
        opacity={0.75}
      />
      <path
        d="M74 136C116 66 164 46 210 46C256 46 304 66 346 136C296 86 254 70 210 70C166 70 124 86 74 136Z"
        fill="var(--accent-sprout)"
        opacity={0.28}
      />
    </svg>
  );
}
