/**
 * Neutral PERAGAAN chip for demo_mode (D03, D06). On dark green headers (phone & Mode panggung)
 * it sits on primary-raised; on the open cream desktop workspace bar it sits on a calm card
 * pill with hairline border. Mode chip (not status badge), so 23/700 on stage, not 30.
 */
export function DemoChip() {
  return (
    <span
      data-testid="demo-chip"
      className="inline-flex items-center rounded-sm bg-primary-raised px-2.5 py-1 text-badge text-primary-foreground uppercase lg:border lg:border-border lg:bg-card lg:text-muted-foreground stage:border-0 stage:bg-primary-raised stage:px-3 stage:text-stage-body-lg stage:text-primary-foreground"
    >
      Peragaan
    </span>
  );
}
