import { ClipboardList } from "lucide-react";
import Link from "next/link";
import { EmptyState } from "@/components/states/empty-state";
import { buttonVariants } from "@/components/ui/button";
import { DESTINATIONS } from "@/lib/nav";
import { cn } from "@/lib/utils";

/**
 * L-B2 Beranda petugas (field officer's landing screen). Its content (open alerts) is W03+;
 * the census entry already works. No message text here, ever (K46).
 */
export default function FieldHomePage() {
  return (
    <div className="max-w-[720px]">
      <h1 className="mb-4 text-title-mobile lg:text-title">Beranda</h1>
      <Link href={DESTINATIONS.census.href} className={cn(buttonVariants(), "mb-4 h-14 w-full text-body-lg")}>
        <ClipboardList aria-hidden />
        Isi sensus
      </Link>
      <EmptyState>Daftar peringatan untuk petugas belum tersedia.</EmptyState>
    </div>
  );
}
