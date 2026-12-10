import { fmtNum } from "@/lib/format";

/**
 * Straight peat scale (design-full "Skala gambut"): peat-track lane, earth fill up to the
 * current depth, a 3 px foreground mark at the limit labelled "batas 40". Neutral: the zone
 * chip says the words; yellow/red only appear on an open peat alert card.
 */
export function PeatScale({ depth, limit, max }: { depth: number; limit: number; max: number }) {
  const pct = (v: number) => `${Math.min(100, Math.max(0, (v / max) * 100))}%`;
  return (
    <div data-testid="peat-scale" className="mt-auto pt-3">
      <div className="relative h-5">
        <span className="absolute -translate-x-1/2 text-label whitespace-nowrap" style={{ left: pct(limit) }}>
          batas {fmtNum(limit)}
        </span>
      </div>
      <div
        role="img"
        aria-label={`Muka air ${fmtNum(depth)} cm di bawah permukaan, batas ${fmtNum(limit)} cm, skala 0 sampai ${max} cm`}
        className="relative mt-1 h-3.5 rounded-full bg-peat-track"
      >
        <div className="h-full rounded-full bg-earth" style={{ width: pct(depth) }} />
        <div className="absolute -top-1.5 -bottom-1.5 w-[3px] -translate-x-1/2 bg-foreground" style={{ left: pct(limit) }} />
      </div>
      <div className="mt-1 flex justify-between text-label text-muted-foreground">
        <span>0</span>
        <span>{max} cm</span>
      </div>
    </div>
  );
}
