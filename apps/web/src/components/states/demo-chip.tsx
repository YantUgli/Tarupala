/**
 * Neutral PERAGAAN chip for demo_mode (D03, D06): primary-raised on the green header.
 * It is a mode chip, not a status badge, so on stage it is 23 px/700 (stage-body-lg), not 30.
 */
export function DemoChip() {
  return (
    <span
      data-testid="demo-chip"
      className="inline-flex items-center rounded-sm bg-primary-raised px-2.5 py-1 text-badge text-primary-foreground uppercase stage:px-3 stage:text-stage-body-lg"
    >
      Peragaan
    </span>
  );
}
