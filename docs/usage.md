# Usage guide

A walkthrough of a typical session, and what the numbers actually mean.

> Only scan systems you own or have explicit permission to test.

## Your first scan

Start with your own machine — authorization is not in question:

1. **New scan** in the top right.
2. Target: **`host.docker.internal`** if you are running NetScope with Docker
   (this is your computer as seen from inside the container), or `127.0.0.1` if
   you are running the backend directly on your machine.
3. Profile: **Quick**.
4. Tick the authorization box, then **Start scan**.

> Under Docker, `127.0.0.1` refers to the *container's* own loopback, not your
> computer, so it will find nothing useful.

You land on the scan page, which polls until nmap finishes. A Quick scan of a
single host takes seconds.

## Choosing a profile

| Profile | What it does | Use it when |
|---|---|---|
| **Quick** | Top 100 TCP ports, no version detection | First look at an unfamiliar host or range |
| **Service** | Top 1000 ports with `-sV` | You need to know *what* is listening, not just that something is |
| **Full TCP** | All 65,535 ports with `-sV` | You need certainty nothing was missed. Slow — budget 10–60 minutes per host |
| **Custom** | Port range, timing, technique and detection options | Anything the presets do not cover |

The exact arguments each profile uses are shown on the scan form and on the
scan page after it runs. NetScope never hides what it ran.

### When to reach for Custom

- **The host ignores pings.** Tick *Skip host discovery* (`-Pn`). Common on lab
  networks and hardened hosts, which otherwise appear "down".
- **You only care about specific ports.** Choose *Specific ports* and enter
  something like `22,80,443,8080-8090`.
- **You want to be gentler.** Set timing to *Polite*.
- **You want service banners without a full sweep.** Top 100 ports plus service
  detection is often the best time/information trade.

## Reading results

### Port states

| State | Meaning |
|---|---|
| **open** | Something is listening and accepted the connection |
| **filtered** | No response — a firewall dropped the probe. NetScope cannot tell whether anything is behind it |
| **closed** | The host responded, but nothing is listening on that port |

`filtered` is genuinely ambiguous, which is why it is styled as a warning
rather than a negative result. Results default to showing open ports; widen the
state filter to see the rest.

### Service and version

Only populated when the profile ran version detection. `nginx 1.18.0` means
nmap's probes matched a fingerprint — it is a strong signal, not proof. Banners
can be altered by the host.

### OS detection

Requires raw sockets, so it is unavailable unless
`NETSCOPE_ENABLE_PRIVILEGED_SCANS=true` and the process has the necessary
privileges. When shown, the percentage is nmap's own confidence.

### Exposure observations

The dashboard flags patterns worth a second look — cleartext protocols, exposed
management services, hosts with an unusually broad surface.

These are **observations, not vulnerability findings**. NetScope does not probe
for exploitability and makes no claim that anything listed is exploitable.
"Remote Desktop reachable" means exactly that, and may be entirely intentional
on your network.

## Working across scans

### Hosts

**Hosts** aggregates every address across all scans. The host page shows the
current picture, all observed ports, the scans that saw it, and notes.

### Notes

Notes attach to the **address**, not the scan, so they survive rescans. This is
what makes NetScope useful during a lab session:

> Port 8080 runs a Squid proxy — check whether it allows CONNECT to internal
> hosts.

### Comparison

Run the same target twice and compare the scans to see what changed: hosts that
appeared or stopped responding, ports that opened or closed, services whose
version changed. Useful for confirming a firewall change did what you expected.

### Network map

Hosts and their open ports as an interactive graph. Drag to pan, Ctrl+scroll to
zoom, click a host to inspect it. It is deliberately deterministic — the same
scan always draws the same picture, so comparing two scans visually is
meaningful.

Ports per host are capped in the map for legibility; the results table is the
right tool for a full-TCP sweep.

## Reports

From any completed scan:

| Format | Best for |
|---|---|
| **JSON** | Feeding another tool. Complete structured output |
| **CSV** | Spreadsheets. One row per port |
| **HTML** | Sharing or archiving. Self-contained, works offline |
| **PDF** | Attaching to a write-up or report |

All four render the same underlying data, so they cannot disagree.

## Troubleshooting

**"nmap not found"** — nmap is not installed or not on PATH. With Docker it
ships in the backend image; check the container is running. Locally, install it
and restart the backend.

**Everything shows as `filtered`** — a firewall is dropping probes. Try a
custom scan with *Skip host discovery*, and consider that the host may simply
be blocking you.

**A host you know is up shows as down** — it is not replying to discovery
probes. Tick *Skip host discovery*.

**No MAC addresses on LAN hosts under Docker** — MAC detection needs layer-2
adjacency, which a NAT'd container does not have. Run the backend natively if
you need it.

**Scan timed out** — the target range or port set was too large for the
configured budget. Narrow the range, pick a faster profile, or raise
`NETSCOPE_SCAN_TIMEOUT_SECONDS`.

**"Range covers N addresses, which exceeds the configured limit"** — scan a
smaller prefix, or raise `NETSCOPE_MAX_CIDR_HOSTS`. The cap exists so a typo
like `/8` does not start a multi-day scan.

**Scan failed with a resolution error** — the hostname does not resolve from
where the backend runs. Inside Docker that is the container's DNS, not your
host's.
