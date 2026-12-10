import { EmptyState } from "./empty-state";

/** Screen that a later ticket builds (W03+): title + neutral "Belum tersedia". */
export function NotYet({ title, note }: { title: string; note?: string }) {
  return (
    <>
      <h1 className="mb-4 text-title-mobile lg:text-title">{title}</h1>
      <EmptyState>
        Belum tersedia.{note ? ` ${note}` : ""}
      </EmptyState>
    </>
  );
}
