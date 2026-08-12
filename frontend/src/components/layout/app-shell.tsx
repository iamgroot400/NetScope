"use client";

import { Menu, Plus, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Sidebar } from "@/components/layout/sidebar";
import { ScannerIndicator } from "@/components/layout/scanner-indicator";
import { Button } from "@/components/ui/button";

/**
 * Application chrome: fixed sidebar on desktop, off-canvas below `lg`.
 *
 * The layout is desktop-first on purpose — this is an analysis tool, and the
 * tables it renders want horizontal room. Narrow screens get the same
 * information with the navigation collapsed rather than a different product.
 */
export function AppShell({ children }: { children: React.ReactNode }) {
  const [navOpen, setNavOpen] = useState(false);

  return (
    <div className="flex min-h-dvh">
      <aside className="hidden w-56 shrink-0 lg:block">
        <div className="fixed inset-y-0 w-56">
          <Sidebar />
        </div>
      </aside>

      {navOpen ? (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setNavOpen(false)}
            className="absolute inset-0 bg-black/60"
          />
          {/* Closing on navigation is handled by the link callback rather than
              an effect on pathname, which would fire an extra render pass. */}
          <div className="absolute inset-y-0 left-0 w-60">
            <Sidebar onNavigate={() => setNavOpen(false)} />
          </div>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-13 items-center gap-3 border-b border-border bg-background/85 px-4 backdrop-blur-sm lg:px-6">
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-label={navOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={navOpen}
            onClick={() => setNavOpen((open) => !open)}
          >
            {navOpen ? <X className="size-4" /> : <Menu className="size-4" />}
          </Button>

          <div className="flex-1" />

          <ScannerIndicator />

          <Button asChild size="sm">
            <Link href="/scans/new">
              <Plus className="size-4" aria-hidden />
              New scan
            </Link>
          </Button>
        </header>

        <main className="min-w-0 flex-1 px-4 py-6 lg:px-6 lg:py-7">{children}</main>
      </div>
    </div>
  );
}
