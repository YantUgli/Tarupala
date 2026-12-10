import { Suspense, type ReactNode } from "react";
import { AppFrame, FrameSkeleton } from "@/components/shell/app-frame";

// AppFrame reads the URL (usePathname), so it sits in Suspense with a header-shaped fallback.
export default function Layout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<FrameSkeleton />}>
      <AppFrame>{children}</AppFrame>
    </Suspense>
  );
}
