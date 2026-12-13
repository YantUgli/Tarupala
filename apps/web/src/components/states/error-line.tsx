import { CircleAlert } from "lucide-react";

/** A neutral error sentence (foreground + icon): yellow and red are reserved for alert levels. */
export function ErrorLine({ id, message, testId }: { id?: string; message?: string | null; testId?: string }) {
  if (!message) return null;
  return (
    <p id={id} role="alert" data-testid={testId} className="mt-2 flex items-start gap-1.5 text-body text-foreground">
      <CircleAlert aria-hidden className="mt-0.5 size-5 shrink-0" />
      {message}
    </p>
  );
}
