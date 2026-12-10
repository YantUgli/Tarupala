import type { ReactNode } from "react";

/** Page title + content inside the app shell. */
export function Screen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <>
      <h1 className="mb-4 text-title-mobile lg:text-title">{title}</h1>
      {children}
    </>
  );
}
