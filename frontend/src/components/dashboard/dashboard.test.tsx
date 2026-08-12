import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BarList } from "@/components/bar-list";
import { LatestScanStrip } from "@/components/dashboard/latest-scan-strip";
import { RiskObservations } from "@/components/dashboard/risk-observations";
import { makeScanSummary, makeStatistics } from "@/test/fixtures";

describe("LatestScanStrip", () => {
  it("leads with the target, status and headline counts", () => {
    render(<LatestScanStrip scan={makeScanSummary()} />);

    expect(screen.getByText("10.0.0.0/29")).toBeInTheDocument();
    expect(screen.getByText("Completed")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument(); // hosts up
    expect(screen.getByText("35s")).toBeInTheDocument();
  });

  it("links to the full scan", () => {
    render(<LatestScanStrip scan={makeScanSummary({ id: "abc123" })} />);
    expect(screen.getByRole("link")).toHaveAttribute("href", "/scans/abc123");
  });

  it("surfaces the failure reason for a failed scan", () => {
    render(
      <LatestScanStrip
        scan={makeScanSummary({
          status: "failed",
          error_message: "Host seems down.",
        })}
      />,
    );

    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(screen.getByText("Host seems down.")).toBeInTheDocument();
  });

  it("does not invent a duration for a scan that has not finished", () => {
    render(
      <LatestScanStrip
        scan={makeScanSummary({ status: "running", duration_seconds: null })}
      />,
    );
    expect(screen.getByText("—")).toBeInTheDocument();
  });
});

describe("BarList", () => {
  it("renders each entry with its label and value", () => {
    render(
      <BarList
        items={[
          { label: 22, meta: "ssh", value: 4 },
          { label: 80, meta: "http", value: 2 },
        ]}
      />,
    );

    expect(screen.getByText("22")).toBeInTheDocument();
    expect(screen.getByText("ssh")).toBeInTheDocument();
    expect(screen.getByText("4")).toBeInTheDocument();
  });

  it("shows the supplied empty message rather than an empty box", () => {
    render(<BarList items={[]} emptyMessage="No open ports observed yet." />);
    expect(screen.getByText("No open ports observed yet.")).toBeInTheDocument();
  });

  it("scales bar widths against the largest value", () => {
    const { container } = render(
      <BarList
        items={[
          { label: "a", value: 10 },
          { label: "b", value: 5 },
        ]}
      />,
    );

    const bars = container.querySelectorAll<HTMLElement>("[aria-hidden]");
    expect(bars[0].style.width).toBe("100%");
    expect(bars[1].style.width).toBe("50%");
  });
});

describe("RiskObservations", () => {
  it("shows severity, description and affected hosts", () => {
    render(<RiskObservations indicators={makeStatistics().risk_indicators} />);

    expect(screen.getByText("medium")).toBeInTheDocument();
    expect(
      screen.getByText(/Remote Desktop reachable on the scanned network/),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "10.0.0.8" })).toHaveAttribute(
      "href",
      "/hosts/10.0.0.8",
    );
  });

  it("collapses a long host list instead of rendering hundreds of links", () => {
    const hosts = Array.from({ length: 10 }, (_, index) => `10.0.0.${index + 1}`);
    render(
      <RiskObservations
        indicators={[
          {
            severity: "low",
            title: "Cleartext service exposed: http",
            description: "HTTP transmits data without transport encryption.",
            count: hosts.length,
            hosts,
          },
        ]}
      />,
    );

    expect(screen.getAllByRole("link")).toHaveLength(6);
    expect(screen.getByText("+4 more")).toBeInTheDocument();
  });
});
