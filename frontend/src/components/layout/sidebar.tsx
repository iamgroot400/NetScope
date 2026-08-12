"use client";

import {
  Activity,
  LayoutGrid,
  Network,
  Radar,
  Server,
  Settings,
  Share2,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { GITHUB_URL } from "@/lib/constants";
import { cn } from "@/lib/utils";

const PRIMARY_NAV = [
  { href: "/", label: "Overview", icon: LayoutGrid, exact: true },
  { href: "/scans", label: "Scans", icon: Activity },
  { href: "/hosts", label: "Hosts", icon: Server },
  { href: "/services", label: "Services", icon: Network },
  { href: "/map", label: "Network map", icon: Share2 },
] as const;

const SECONDARY_NAV = [
  { href: "/settings", label: "Settings", icon: Settings },
] as const;

function isActive(pathname: string, href: string, exact?: boolean) {
  if (exact) return pathname === href;
  return pathname === href || pathname.startsWith(`${href}/`);
}

function NavLink({
  href,
  label,
  icon: Icon,
  active,
  onNavigate,
}: {
  href: string;
  label: string;
  icon: typeof Activity;
  active: boolean;
  onNavigate?: () => void;
}) {
  return (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "relative flex items-center gap-2.5 rounded-control px-2.5 py-1.5 text-sm transition-colors",
        active
          ? "bg-surface-raised font-medium text-foreground"
          : "text-muted hover:bg-surface hover:text-foreground",
      )}
    >
      {/* The accent bar is the primary active signal; colour alone is not. */}
      <span
        aria-hidden
        className={cn(
          "absolute left-0 top-1/2 h-4 w-0.5 -translate-y-1/2 rounded-full bg-primary transition-opacity",
          active ? "opacity-100" : "opacity-0",
        )}
      />
      <Icon className={cn("size-4 shrink-0", active ? "text-primary" : "text-subtle")} aria-hidden />
      {label}
    </Link>
  );
}

export function Sidebar({ onNavigate }: { onNavigate?: () => void } = {}) {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Primary"
      className="flex h-full flex-col gap-6 border-r border-border bg-surface-inset px-3 py-4"
    >
      <Link
        href="/"
        onClick={onNavigate}
        className="flex items-center gap-2.5 px-1.5 py-0.5"
      >
        <Radar className="size-5 text-primary" aria-hidden />
        <span className="text-base font-semibold tracking-tight">NetScope</span>
      </Link>

      <div className="flex flex-1 flex-col gap-0.5">
        {PRIMARY_NAV.map((item) => (
          <NavLink
            key={item.href}
            {...item}
            onNavigate={onNavigate}
            active={isActive(pathname, item.href, "exact" in item ? item.exact : false)}
          />
        ))}
      </div>

      <div className="flex flex-col gap-0.5 border-t border-border pt-3">
        {SECONDARY_NAV.map((item) => (
          <NavLink
            key={item.href}
            {...item}
            onNavigate={onNavigate}
            active={isActive(pathname, item.href)}
          />
        ))}
        <Link
          href="/about"
          onClick={onNavigate}
          className="rounded-control px-2.5 py-1.5 text-xs text-subtle transition-colors hover:text-foreground"
        >
          About &amp; documentation
        </Link>
        <a
          href={GITHUB_URL}
          target="_blank"
          rel="noreferrer noopener"
          className="rounded-control px-2.5 py-1.5 text-xs text-subtle transition-colors hover:text-foreground"
        >
          GitHub ↗
        </a>
      </div>
    </nav>
  );
}
