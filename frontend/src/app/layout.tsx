import type { Metadata, Viewport } from "next";
import { Toaster } from "sonner";

import { AppShell } from "@/components/layout/app-shell";
import { TooltipProvider } from "@/components/ui/tooltip";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "NetScope",
    template: "%s · NetScope",
  },
  description:
    "Self-hosted network reconnaissance dashboard. Runs nmap locally and keeps every result on your machine.",
  applicationName: "NetScope",
  // A local tool should never be indexed if someone port-forwards it.
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#15181f",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-control focus:bg-primary focus:px-3 focus:py-2 focus:text-sm focus:font-medium focus:text-primary-foreground"
        >
          Skip to content
        </a>
        <TooltipProvider delayDuration={250}>
          <AppShell>
            <div id="main">{children}</div>
          </AppShell>
        </TooltipProvider>
        <Toaster
          theme="dark"
          position="bottom-right"
          toastOptions={{
            style: {
              background: "var(--color-surface-raised)",
              border: "1px solid var(--color-border-strong)",
              color: "var(--color-foreground)",
              fontSize: "13px",
            },
          }}
        />
      </body>
    </html>
  );
}
