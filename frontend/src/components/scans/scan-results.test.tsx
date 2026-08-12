import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ScanResults } from "@/components/scans/scan-results";
import { makeHost, makePort } from "@/test/fixtures";

const HOSTS = [
  makeHost(),
  makeHost({
    id: "host-2",
    ip_address: "10.0.0.8",
    hostname: null,
    os_name: "Microsoft Windows Server 2019",
    os_family: "Windows",
    mac_address: null,
    mac_vendor: null,
    ports: [
      makePort({
        id: "p3389",
        number: 3389,
        service: {
          name: "ms-wbt-server",
          product: "Microsoft Terminal Services",
          version: null,
          extra_info: null,
          tunnel: null,
          confidence: 10,
          cpe: null,
        },
      }),
    ],
  }),
];

describe("ScanResults", () => {
  it("groups results by host with its identifying context", () => {
    render(<ScanResults hosts={HOSTS} />);

    expect(screen.getByRole("link", { name: "10.0.0.5" })).toBeInTheDocument();
    expect(screen.getByText("web01.lab.local")).toBeInTheDocument();
    expect(screen.getByText(/Linux 4.15 - 5.8 \(92%\)/)).toBeInTheDocument();
    expect(screen.getByText(/00:0C:29:AB:CD:EF · VMware/)).toBeInTheDocument();
  });

  it("links each host to its detail page", () => {
    render(<ScanResults hosts={HOSTS} />);
    expect(screen.getByRole("link", { name: "10.0.0.5" })).toHaveAttribute(
      "href",
      "/hosts/10.0.0.5",
    );
  });

  it("defaults to showing open ports only", () => {
    render(<ScanResults hosts={HOSTS} />);
    expect(screen.getByText("ssh")).toBeInTheDocument();
    // 3306 is filtered on the fixture host, so it is hidden by default.
    expect(screen.queryByText("mysql")).not.toBeInTheDocument();
  });

  it("searching a service keeps the hosts that run it", async () => {
    const user = userEvent.setup();
    render(<ScanResults hosts={HOSTS} />);

    await user.type(screen.getByLabelText(/search results/i), "ms-wbt");

    expect(screen.getByRole("link", { name: "10.0.0.8" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "10.0.0.5" })).not.toBeInTheDocument();
  });

  it("searching an address narrows to that host", async () => {
    const user = userEvent.setup();
    render(<ScanResults hosts={HOSTS} />);

    await user.type(screen.getByLabelText(/search results/i), "10.0.0.5");

    expect(screen.getByRole("link", { name: "10.0.0.5" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "10.0.0.8" })).not.toBeInTheDocument();
  });

  it("explains an empty search result rather than showing a blank page", async () => {
    const user = userEvent.setup();
    render(<ScanResults hosts={HOSTS} />);

    await user.type(screen.getByLabelText(/search results/i), "zzzz-no-match");
    expect(screen.getByText(/No hosts match those filters/i)).toBeInTheDocument();
  });

  it("shows an actionable empty state when the scan found nothing", () => {
    render(<ScanResults hosts={[]} />);

    expect(screen.getByText(/No hosts responded/i)).toBeInTheDocument();
    expect(screen.getByText(/host discovery skipped/i)).toBeInTheDocument();
  });

  it("offers a service filter built from the observed services", async () => {
    render(<ScanResults hosts={HOSTS} />);
    expect(
      screen.getByLabelText(/filter by service/i),
    ).toBeInTheDocument();
  });
});
