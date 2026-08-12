import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { NewScanForm } from "@/components/scans/new-scan-form";
import { PROFILES, makeScan, makeScannerStatus } from "@/test/fixtures";

const push = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push, refresh: vi.fn() }),
}));

const createScan = vi.fn();
vi.mock("@/lib/client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/client")>("@/lib/client");
  return { ...actual, createScan: (...args: unknown[]) => createScan(...args) };
});

vi.mock("sonner", () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}));

function renderForm(scanner = makeScannerStatus()) {
  return render(<NewScanForm profiles={PROFILES} scanner={scanner} />);
}

beforeEach(() => {
  push.mockReset();
  createScan.mockReset();
});

describe("NewScanForm", () => {
  it("keeps submit disabled until a target and the authorization box are provided", async () => {
    const user = userEvent.setup();
    renderForm();

    const submit = screen.getByRole("button", { name: /start scan/i });
    expect(submit).toBeDisabled();

    await user.type(screen.getByLabelText(/target address/i), "10.0.0.5");
    expect(submit).toBeDisabled(); // target alone is not enough

    await user.click(screen.getByRole("checkbox", { name: /permission to scan/i }));
    expect(submit).toBeEnabled();
  });

  it("submits the target, profile and attestation", async () => {
    const user = userEvent.setup();
    createScan.mockResolvedValue(makeScan({ id: "scan-9" }));
    renderForm();

    await user.type(screen.getByLabelText(/target address/i), "192.168.1.0/24");
    await user.click(screen.getByRole("radio", { name: /service scan/i }));
    await user.click(screen.getByRole("checkbox", { name: /permission to scan/i }));
    await user.click(screen.getByRole("button", { name: /start scan/i }));

    await waitFor(() => expect(createScan).toHaveBeenCalledTimes(1));
    expect(createScan).toHaveBeenCalledWith({
      target: "192.168.1.0/24",
      profile: "service",
      options: null,
      authorized: true,
    });
  });

  it("navigates to the new scan on success", async () => {
    const user = userEvent.setup();
    createScan.mockResolvedValue(makeScan({ id: "scan-9" }));
    renderForm();

    await user.type(screen.getByLabelText(/target address/i), "10.0.0.5");
    await user.click(screen.getByRole("checkbox", { name: /permission to scan/i }));
    await user.click(screen.getByRole("button", { name: /start scan/i }));

    await waitFor(() => expect(push).toHaveBeenCalledWith("/scans/scan-9"));
  });

  it("surfaces a rejected target from the API instead of failing silently", async () => {
    const user = userEvent.setup();
    createScan.mockRejectedValue(
      new Error("Target contains disallowed characters: ';'"),
    );
    renderForm();

    await user.type(screen.getByLabelText(/target address/i), "10.0.0.5");
    await user.click(screen.getByRole("checkbox", { name: /permission to scan/i }));
    await user.click(screen.getByRole("button", { name: /start scan/i }));

    expect(
      await screen.findByText(/Target contains disallowed characters/i),
    ).toBeInTheDocument();
    expect(push).not.toHaveBeenCalled();
  });

  it("re-enables the button after a failure so the user can retry", async () => {
    const user = userEvent.setup();
    createScan.mockRejectedValue(new Error("boom"));
    renderForm();

    await user.type(screen.getByLabelText(/target address/i), "10.0.0.5");
    await user.click(screen.getByRole("checkbox", { name: /permission to scan/i }));
    await user.click(screen.getByRole("button", { name: /start scan/i }));

    await waitFor(() =>
      expect(screen.getByRole("button", { name: /start scan/i })).toBeEnabled(),
    );
  });

  it("blocks submission and explains why when nmap is missing", async () => {
    const user = userEvent.setup();
    renderForm(makeScannerStatus({ nmap_available: false, nmap_version: null }));

    await user.type(screen.getByLabelText(/target address/i), "10.0.0.5");
    await user.click(screen.getByRole("checkbox", { name: /permission to scan/i }));

    expect(screen.getByRole("button", { name: /start scan/i })).toBeDisabled();
    expect(screen.getByText(/nmap is not available on the server/i)).toBeInTheDocument();
  });

  it("shows custom options only for the custom profile", async () => {
    const user = userEvent.setup();
    renderForm();

    expect(screen.queryByText(/custom options/i)).not.toBeInTheDocument();
    await user.click(screen.getByRole("radio", { name: /^custom/i }));
    expect(screen.getByText(/custom options/i)).toBeInTheDocument();
  });

  it("announces the range limit the instance enforces", () => {
    renderForm(makeScannerStatus({ max_cidr_hosts: 256 }));
    expect(screen.getByText(/capped at 256 addresses/i)).toBeInTheDocument();
  });

  it("warns when the instance restricts targets to an allowlist", () => {
    renderForm(makeScannerStatus({ allowed_target_networks: ["10.10.10.0/24"] }));
    expect(screen.getByText(/restricts scan targets/i)).toBeInTheDocument();
    expect(screen.getByText("10.10.10.0/24")).toBeInTheDocument();
  });

  it("fills the target field from an example chip", async () => {
    const user = userEvent.setup();
    renderForm();

    await user.click(screen.getByRole("button", { name: "127.0.0.1" }));
    expect(screen.getByLabelText(/target address/i)).toHaveValue("127.0.0.1");
  });
});
