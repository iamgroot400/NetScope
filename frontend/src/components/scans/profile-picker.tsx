"use client";

import { Check } from "lucide-react";

import { cn } from "@/lib/utils";
import type { ProfileInfo, ScanProfileKey } from "@/types/api";

/**
 * Profile selection as a radio group of rows.
 *
 * Rows rather than tiles: the descriptions and timing estimates are the part
 * that actually informs the choice, and rows give them room to be read.
 */
export function ProfilePicker({
  profiles,
  value,
  onChange,
}: {
  profiles: ProfileInfo[];
  value: ScanProfileKey;
  onChange: (profile: ScanProfileKey) => void;
}) {
  return (
    <div role="radiogroup" aria-label="Scan profile" className="grid gap-2">
      {profiles.map((profile) => {
        const selected = profile.key === value;
        return (
          <button
            key={profile.key}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(profile.key)}
            className={cn(
              "flex items-start gap-3 rounded-panel border px-4 py-3 text-left transition-colors",
              selected
                ? "border-primary bg-primary-subtle/15"
                : "border-border bg-surface hover:border-border-strong",
            )}
          >
            <span
              aria-hidden
              className={cn(
                "mt-0.5 flex size-4 shrink-0 items-center justify-center rounded-full border",
                selected ? "border-primary bg-primary" : "border-border-strong",
              )}
            >
              {selected ? (
                <Check className="size-2.5 stroke-3 text-primary-foreground" />
              ) : null}
            </span>

            <span className="min-w-0 flex-1">
              <span className="flex flex-wrap items-baseline gap-x-2.5 gap-y-1">
                <span className="text-sm font-medium text-foreground">{profile.label}</span>
                <span className="text-xs text-subtle">{profile.estimated_duration}</span>
              </span>
              <span className="mt-1 block text-xs leading-relaxed text-muted">
                {profile.description}
              </span>
              {profile.arguments.length > 0 ? (
                <span className="data mt-1.5 block text-[12px] text-subtle">
                  {profile.arguments.join(" ")}
                </span>
              ) : null}
            </span>
          </button>
        );
      })}
    </div>
  );
}
