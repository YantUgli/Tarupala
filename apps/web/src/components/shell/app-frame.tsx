"use client";

import { useQueryClient } from "@tanstack/react-query";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useApiReady } from "@/components/providers";
import { OfflineBand } from "@/components/states/offline-band";
import { PageSkeleton } from "@/components/states/skeleton";
import { Button } from "@/components/ui/button";
import { ApiError, isOffline } from "@/lib/api/client";
import { useMe, useOverview } from "@/lib/api/queries";
import { useCensusAutoFlush } from "@/lib/census-sync";
import { fmtClock } from "@/lib/format";
import { activeCooperative, canOpen, DESTINATIONS, homeFor, type Me } from "@/lib/nav";
import { SessionContext } from "@/lib/session/context";
import { setStage, useStage } from "@/lib/stage";
import { DESKTOP_QUERY, useMediaQuery } from "@/lib/use-media-query";
import { AccountButton, AccountPanel } from "./account";
import { AppHeader } from "./app-header";
import { BottomTabs } from "./bottom-tabs";
import { SideNav } from "./side-nav";
import { StageExit } from "./stage-toggle";

/** Header-shaped placeholder while the session loads (no flashing animation). */
export function FrameSkeleton() {
  return (
    <div className="flex min-h-full flex-1 flex-col lg:grid lg:grid-cols-[240px_minmax(0,1fr)] stage:flex stage:flex-col">
      <div className="hidden bg-sidebar lg:block stage:hidden" />
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="h-16 bg-primary lg:h-14 lg:border-b lg:border-border lg:bg-background stage:h-[84px] stage:bg-primary" />
        <main className="flex-1 px-4 py-5 lg:px-8 lg:py-6">
          <PageSkeleton />
        </main>
      </div>
    </div>
  );
}

/**
 * The signed-in app: loads the session (getMe), keeps a role on screens the D04 matrix gives
 * it, runs the one shared overview poll, and lays out header + navigation for the width:
 * bottom tabs below 1024 px, labelled side navigation from 1024 px (D04 5a), neither on stage.
 */
export function AppFrame({ children }: { children: ReactNode }) {
  const ready = useApiReady();
  const me = useMe(ready);
  const router = useRouter();
  const pathname = usePathname();

  const unauthenticated = me.error instanceof ApiError && me.error.status === 401;
  const role = me.data?.user.role;
  const allowed = role ? canOpen(role, pathname) : true;

  useEffect(() => {
    if (unauthenticated) router.replace("/masuk");
  }, [unauthenticated, router]);

  useEffect(() => {
    if (!me.data || allowed) return;
    // /sensus is the field officer's Beranda; other roles came to fill in a census.
    router.replace(pathname === DESTINATIONS.fieldHome.href ? DESTINATIONS.census.href : homeFor(me.data));
  }, [me.data, allowed, pathname, router]);

  if (!ready || me.isPending || unauthenticated || (me.data && !allowed)) return <FrameSkeleton />;
  if (me.error) {
    return (
      <div className="flex min-h-full flex-1 flex-col">
        <div className="h-16 bg-primary" />
        {isOffline(me.error) && <OfflineBand lastTime={null} />}
        <main className="space-y-4 px-4 py-5 lg:px-8">
          <p className="text-body">Data akun belum bisa diambil.</p>
          <Button variant="secondary" onClick={() => me.refetch()}>
            Coba lagi
          </Button>
        </main>
      </div>
    );
  }
  return (
    <SignedIn me={me.data} pathname={pathname}>
      {children}
    </SignedIn>
  );
}

function SignedIn({ me, pathname, children }: { me: Me; pathname: string; children: ReactNode }) {
  const cooperative = activeCooperative(me);
  const overview = useOverview(cooperative.id);
  // Isian sensus waiting on this phone are sent whenever the signed-in app is open (W08).
  useCensusAutoFlush(cooperative.id, useQueryClient());
  const isDesktop = useMediaQuery(DESKTOP_QUERY);
  const stage = useStage();
  const [accountOpen, setAccountOpen] = useState(false);

  // Esc leaves Mode panggung (the navigation that holds the switch is hidden on stage).
  useEffect(() => {
    if (!stage) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setStage(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [stage]);

  // Close the phone account panel on navigation (state adjusted during render, not in an effect).
  const [panelPath, setPanelPath] = useState(pathname);
  if (panelPath !== pathname) {
    setPanelPath(pathname);
    setAccountOpen(false);
  }

  const tz = overview.data?.cooperative.timezone ?? cooperative.timezone;
  const lastTime = overview.data ? fmtClock(overview.data.server_time, tz) : null;
  const offline = overview.isError && isOffline(overview.error);
  const demoMode = overview.data?.demo_mode ?? cooperative.demo_mode;
  const showTabs = !isDesktop;

  const coopName = overview.data?.cooperative.name ?? cooperative.name;

  return (
    <SessionContext.Provider value={{ me, cooperative }}>
      <StageExit />
      <div className="flex min-h-full flex-1 flex-col lg:grid lg:grid-cols-[240px_minmax(0,1fr)] stage:flex stage:flex-col print:block">
        {isDesktop && <SideNav me={me} cooperativeName={coopName} pathname={pathname} />}
        <div className="flex min-w-0 flex-1 flex-col">
          <AppHeader
            cooperativeName={coopName}
            updatedAt={lastTime}
            demoMode={demoMode}
            account={showTabs ? <AccountButton open={accountOpen} onToggle={() => setAccountOpen((o) => !o)} /> : undefined}
          />
          {offline && <OfflineBand lastTime={lastTime} />}
          {showTabs && accountOpen && (
            <div className="print:hidden">
              <AccountPanel me={me} />
            </div>
          )}
          <main id="isi" className="min-w-0 flex-1 px-4 pt-5 pb-28 lg:px-8 lg:pt-6 lg:pb-8 stage:px-6 stage:pt-5 stage:pb-5 print:p-0">
            {children}
          </main>
        </div>
        {showTabs && <BottomTabs role={me.user.role} pathname={pathname} />}
      </div>
    </SessionContext.Provider>
  );
}
