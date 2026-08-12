import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { PortTable } from "@/components/scans/port-table";
import { makePort } from "@/test/fixtures";

const PORTS = [
  makePort({ id: "p80", number: 80, service: svc("http", "nginx", "1.18.0") }),
  makePort({ id: "p22", number: 22, service: svc("ssh", "OpenSSH", "8.9p1") }),
  makePort({
    id: "p3306",
    number: 3306,
    state: "filtered",
    service: svc("mysql", null, null),
  }),
  makePort({ id: "p443", number: 443, service: svc("https", "nginx", "1.18.0") }),
];

function svc(name: string, product: string | null, version: string | null) {
  return {
    name,
    product,
    version,
    extra_info: null,
    tunnel: null,
    confidence: 10,
    cpe: null,
  };
}

function rowValues() {
  return screen
    .getAllByRole("row")
    .slice(1) // skip the header row
    .map((row) => within(row).getAllByRole("cell")[0].textContent);
}

describe("PortTable", () => {
  it("renders port, service and version columns", () => {
    render(<PortTable ports={PORTS} query="" stateFilter="all" />);

    expect(screen.getByText("ssh")).toBeInTheDocument();
    expect(screen.getByText(/OpenSSH 8.9p1/)).toBeInTheDocument();
    expect(screen.getAllByText("nginx 1.18.0")).toHaveLength(2);
  });

  it("sorts by port number ascending by default", () => {
    render(<PortTable ports={PORTS} query="" stateFilter="all" />);
    expect(rowValues()).toEqual(["22/tcp", "80/tcp", "443/tcp", "3306/tcp"]);
  });

  it("reverses the order when the port header is clicked", async () => {
    const user = userEvent.setup();
    render(<PortTable ports={PORTS} query="" stateFilter="all" />);

    await user.click(screen.getByRole("button", { name: /port/i }));
    expect(rowValues()).toEqual(["3306/tcp", "443/tcp", "80/tcp", "22/tcp"]);
  });

  it("sorts by service name", async () => {
    const user = userEvent.setup();
    render(<PortTable ports={PORTS} query="" stateFilter="all" />);

    await user.click(screen.getByRole("button", { name: /service/i }));
    const services = screen
      .getAllByRole("row")
      .slice(1)
      .map((row) => within(row).getAllByRole("cell")[2].textContent);
    expect(services).toEqual(["http", "https", "mysql", "ssh"]);
  });

  it("marks the sorted column with aria-sort", async () => {
    const user = userEvent.setup();
    render(<PortTable ports={PORTS} query="" stateFilter="all" />);

    const portHeader = screen.getByRole("columnheader", { name: /port/i });
    expect(portHeader).toHaveAttribute("aria-sort", "ascending");

    await user.click(screen.getByRole("button", { name: /port/i }));
    expect(portHeader).toHaveAttribute("aria-sort", "descending");
  });

  it("filters to a single state", () => {
    render(<PortTable ports={PORTS} query="" stateFilter="open" />);
    expect(rowValues()).toEqual(["22/tcp", "80/tcp", "443/tcp"]);
    expect(screen.queryByText("mysql")).not.toBeInTheDocument();
  });

  it("searches across port number, service and product", () => {
    const { rerender } = render(<PortTable ports={PORTS} query="nginx" stateFilter="all" />);
    expect(rowValues()).toEqual(["80/tcp", "443/tcp"]);

    rerender(<PortTable ports={PORTS} query="22" stateFilter="all" />);
    expect(rowValues()).toEqual(["22/tcp"]);
  });

  it("explains an empty result caused by filters", () => {
    render(<PortTable ports={PORTS} query="nothing-matches" stateFilter="all" />);
    expect(screen.getByText(/No ports match the current filters/i)).toBeInTheDocument();
  });

  it("distinguishes a host with no ports from a filtered-out list", () => {
    render(<PortTable ports={[]} query="" stateFilter="all" />);
    expect(screen.getByText(/No ports were reported for this host/i)).toBeInTheDocument();
  });

  it("renders a port with no detected service without crashing", () => {
    render(
      <PortTable
        ports={[makePort({ id: "p8080", number: 8080, service: null })]}
        query=""
        stateFilter="all"
      />,
    );
    const cells = within(screen.getAllByRole("row")[1]).getAllByRole("cell");
    expect(cells[2]).toHaveTextContent("—");
    expect(cells[3]).toHaveTextContent("—");
  });
});
