"use client";

import { Download, FileJson, FileSpreadsheet, FileText, Printer } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Tooltip } from "@/components/ui/tooltip";
import { PROXY_PREFIX, exportUrl } from "@/lib/client";

const FORMATS = [
  {
    format: "json" as const,
    label: "JSON",
    icon: FileJson,
    hint: "Complete structured results, including every port and service field.",
  },
  {
    format: "csv" as const,
    label: "CSV",
    icon: FileSpreadsheet,
    hint: "One row per port. Opens directly in Excel or a spreadsheet.",
  },
  {
    format: "pdf" as const,
    label: "PDF",
    icon: FileText,
    hint: "Formatted report suitable for attaching to an engagement write-up.",
  },
];

/** Export controls. Downloads are plain links so the browser handles saving. */
export function ExportMenu({ scanId }: { scanId: string }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      {FORMATS.map(({ format, label, icon: Icon, hint }) => (
        <Tooltip key={format} content={hint}>
          <Button asChild variant="secondary" size="sm">
            <a href={exportUrl(scanId, format)} download>
              <Icon className="size-4" aria-hidden />
              {label}
            </a>
          </Button>
        </Tooltip>
      ))}

      <Tooltip content="Open the formatted HTML report in a new tab.">
        <Button asChild variant="secondary" size="sm">
          <a
            href={`${PROXY_PREFIX}/scans/${encodeURIComponent(scanId)}/report`}
            target="_blank"
            rel="noreferrer"
          >
            <Printer className="size-4" aria-hidden />
            Report
          </a>
        </Button>
      </Tooltip>
    </div>
  );
}

export { Download };
