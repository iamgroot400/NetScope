import { describe, expect, it } from "vitest";

import {
  compareIpAddresses,
  formatDuration,
  formatLatency,
  formatVersion,
  isActive,
} from "@/lib/format";

describe("formatDuration", () => {
  it("renders sub-second durations in milliseconds", () => {
    expect(formatDuration(0.42)).toBe("420ms");
  });

  it("renders seconds with precision that drops as the value grows", () => {
    expect(formatDuration(2.5)).toBe("2.50s");
    expect(formatDuration(34.72)).toBe("35s");
  });

  it("renders minutes and seconds", () => {
    expect(formatDuration(90)).toBe("1m 30s");
    expect(formatDuration(605)).toBe("10m 05s");
  });

  it("renders hours", () => {
    expect(formatDuration(3900)).toBe("1h 05m");
  });

  it("returns an em dash for a missing duration", () => {
    // A queued scan has no duration yet — that must not render as "0s".
    expect(formatDuration(null)).toBe("—");
    expect(formatDuration(undefined)).toBe("—");
  });
});

describe("formatLatency", () => {
  it("converts seconds to milliseconds", () => {
    expect(formatLatency(0.00042)).toBe("0.42 ms");
    expect(formatLatency(0.125)).toBe("125.0 ms");
  });

  it("handles a missing measurement", () => {
    expect(formatLatency(null)).toBe("—");
  });
});

describe("formatVersion", () => {
  it("joins product and version", () => {
    expect(formatVersion("OpenSSH", "8.9p1")).toBe("OpenSSH 8.9p1");
  });

  it("falls back to whichever part is present", () => {
    expect(formatVersion("nginx", null)).toBe("nginx");
    expect(formatVersion(null, "1.18.0")).toBe("1.18.0");
  });

  it("returns an em dash when nothing was detected", () => {
    expect(formatVersion(null, null)).toBe("—");
  });
});

describe("compareIpAddresses", () => {
  it("sorts numerically rather than lexically", () => {
    const sorted = ["10.0.0.10", "10.0.0.9", "10.0.0.2"].sort(compareIpAddresses);
    expect(sorted).toEqual(["10.0.0.2", "10.0.0.9", "10.0.0.10"]);
  });

  it("orders across octets", () => {
    const sorted = ["192.168.1.1", "10.0.0.1", "172.16.0.1"].sort(compareIpAddresses);
    expect(sorted).toEqual(["10.0.0.1", "172.16.0.1", "192.168.1.1"]);
  });

  it("falls back to string comparison for non-IPv4 values", () => {
    const sorted = ["fd00::2", "fd00::1"].sort(compareIpAddresses);
    expect(sorted).toEqual(["fd00::1", "fd00::2"]);
  });
});

describe("isActive", () => {
  it("treats queued and running as in-flight", () => {
    expect(isActive("queued")).toBe(true);
    expect(isActive("running")).toBe(true);
  });

  it("treats terminal statuses as finished", () => {
    for (const status of ["completed", "failed", "timeout", "cancelled"] as const) {
      expect(isActive(status)).toBe(false);
    }
  });
});
