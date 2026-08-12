"use client";

import { Check, Copy, Terminal } from "lucide-react";
import { useState } from "react";

import { cn } from "@/lib/utils";

/**
 * Shows the exact nmap invocation behind a scan.
 *
 * This is the transparency feature of the product: NetScope is a layer over
 * nmap, so it never hides what it ran. The string is display-only — it comes
 * from the recorded argv and is never fed back into execution.
 */
export function CommandPreview({
  command,
  label = "Command",
  className,
}: {
  command: string;
  label?: string;
  className?: string;
}) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      // Clipboard access can be denied; the text stays selectable regardless.
    }
  }

  return (
    <div
      className={cn(
        "group flex items-start gap-2.5 rounded-panel border border-border bg-surface-inset px-3 py-2.5",
        className,
      )}
    >
      <Terminal className="mt-0.5 size-3.5 shrink-0 text-subtle" aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="eyebrow mb-1">{label}</p>
        <code className="data block overflow-x-auto whitespace-pre text-foreground/90">
          {command}
        </code>
      </div>
      <button
        type="button"
        onClick={copy}
        aria-label={copied ? "Command copied" : "Copy command"}
        className="shrink-0 rounded-control p-1.5 text-subtle transition-colors hover:bg-surface-raised hover:text-foreground"
      >
        {copied ? (
          <Check className="size-3.5 text-success" aria-hidden />
        ) : (
          <Copy className="size-3.5" aria-hidden />
        )}
      </button>
    </div>
  );
}
