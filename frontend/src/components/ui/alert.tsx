import { AlertTriangle, Info, ShieldAlert, XCircle } from "lucide-react";
import type { ComponentProps, ReactNode } from "react";

import { cn } from "@/lib/utils";

const TONES = {
  info: { className: "border-info/25 bg-info-subtle/25 text-info", Icon: Info },
  warning: { className: "border-warning/25 bg-warning-subtle/25 text-warning", Icon: AlertTriangle },
  danger: { className: "border-danger/25 bg-danger-subtle/25 text-danger", Icon: XCircle },
  notice: { className: "border-border bg-surface-raised text-muted", Icon: ShieldAlert },
} as const;

export interface AlertProps extends Omit<ComponentProps<"div">, "title"> {
  tone?: keyof typeof TONES;
  title?: ReactNode;
  icon?: boolean;
}

export function Alert({
  tone = "info",
  title,
  icon = true,
  className,
  children,
  ...props
}: AlertProps) {
  const { className: toneClass, Icon } = TONES[tone];
  return (
    <div
      role="status"
      className={cn("flex gap-3 rounded-lg border px-4 py-3", toneClass, className)}
      {...props}
    >
      {icon ? <Icon className="mt-0.5 size-4 shrink-0" aria-hidden /> : null}
      <div className="min-w-0 flex-1 space-y-1">
        {title ? <p className="text-[13px] font-semibold">{title}</p> : null}
        {children ? (
          <div className="text-[13px] leading-relaxed text-foreground/80">{children}</div>
        ) : null}
      </div>
    </div>
  );
}
