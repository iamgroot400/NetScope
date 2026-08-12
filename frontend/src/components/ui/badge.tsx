import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium leading-4 whitespace-nowrap",
  {
    variants: {
      tone: {
        neutral: "border-border-strong bg-surface-raised text-muted",
        success: "border-success/30 bg-success-subtle/40 text-success",
        warning: "border-warning/30 bg-warning-subtle/40 text-warning",
        danger: "border-danger/30 bg-danger-subtle/40 text-danger",
        info: "border-info/30 bg-info-subtle/40 text-info",
        primary: "border-primary/30 bg-primary-subtle/40 text-primary",
      },
    },
    defaultVariants: { tone: "neutral" },
  },
);

export interface BadgeProps
  extends ComponentProps<"span">,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
}

/** Small filled dot used inside status badges. */
export function Dot({ className }: { className?: string }) {
  return <span className={cn("size-1.5 rounded-full bg-current", className)} aria-hidden />;
}

export { badgeVariants };
