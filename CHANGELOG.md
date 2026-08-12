# Changelog

All notable changes to NetScope are documented here. This project follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

While NetScope is pre-1.0, minor versions may contain breaking changes.

---

## [0.1.0-beta.1] — 2026-08-12

First public beta. NetScope is a self-hosted dashboard around nmap: you clone
the repository, run it with Docker, open `localhost`, and every scan runs on
your machine with the results staying there.

This is a beta because the software is complete and tested but has not yet been
run by anyone other than its author, across the range of networks and platforms
people will actually use it on. The feature set below works; the sharp edges are
listed honestly under **Known limitations**.

> **Only scan systems you own or have explicit permission to test.** Port
> scanning without authorization is illegal in many jurisdictions regardless of
> intent or outcome.

### Getting started

```bash
git clone https://github.com/iamgroot400/netscope.git
cd netscope
docker compose up --build
```

Open <http://localhost:3000>. The API and its OpenAPI docs are at
<http://localhost:8000/docs>.

**Requirements:** Docker Desktop (Windows/macOS) or Docker Engine (Linux).
Nothing else — Python, Node and nmap all ship inside the containers.

A good first scan is `host.docker.internal` with the **Quick** profile — that is
your own computer as seen from inside the container, so authorization is not in
question. Avoid `127.0.0.1`, which inside a container refers to the container
itself rather than your machine.

### Added

**Scanning**

- Four scan profiles: **Quick** (top 100 TCP ports), **Service** (top 1000 with
  version detection), **Full TCP** (all 65,535 with version detection), and
  **Custom**.
- Custom profile controls for port selection, timing, scan technique, service
  and OS detection, safe NSE scripts, and host-discovery skipping — all drawn
  from closed enumerations, never free text.
- Live scan progress with elapsed time, and cancellation of a running scan.
- The exact nmap command behind every scan is shown and copyable. NetScope
  never hides what it ran.

**Results and analysis**

- Per-host port tables with search, filtering by state and service, and
  sortable columns.
- Host inventory aggregating every address across all scans, with OS, MAC,
  vendor and latency where available.
- Host detail pages with persistent notes that survive rescans, because they
  attach to the address rather than to a single scan.
- Service inventory aggregated across scans.
- Interactive network map — a deterministic host → port → service graph with
  zoom, pan, and click-to-inspect.
- Scan comparison: hosts that appeared or stopped responding, ports that opened
  or closed, and services whose version changed between two scans.
- Exposure observations flagging cleartext protocols, exposed management
  services, and hosts with an unusually broad surface.

**Reports**

- Export any completed scan as JSON, CSV, HTML or PDF. All four render from the
  same underlying data, so they cannot disagree.
- The HTML report is fully self-contained and works offline.

**Platform**

- Docker Compose setup with nmap inside the backend image; both ports bound to
  `127.0.0.1` by default.
- SQLite storage in a local volume, with Alembic migrations. The models are
  backend-agnostic, so PostgreSQL is a `NETSCOPE_DATABASE_URL` change.
- Every setting is an environment variable; the running values are visible
  in-app under **Settings**.

### Security

The design decisions that matter, all covered by tests:

- **No shell, ever.** nmap is spawned with `create_subprocess_exec` and an
  argument list. Command strings are never assembled, so shell metacharacters
  have no interpreter to reach.
- **Arguments are built, not parsed.** Every flag originates from a literal in
  the source. No endpoint accepts free-form nmap options, and a denylist
  rejects evasion and attack flags as a second layer.
- **Targets are validated** structurally (IP, CIDR or hostname) and by policy
  (range size cap, optional network allowlist, refusal of multicast, broadcast
  and reserved space) before reaching the scanner.
- **Execution is bounded** by a wall-clock timeout with terminate-then-kill
  escalation, a per-host timeout, a concurrency limit, and rate limiting on
  scan creation.
- **XML is parsed with defusedxml**, so entity-expansion and XXE classes of
  attack are structurally unavailable.
- **CSV exports are sanitised** against spreadsheet formula injection, since
  hostnames come from PTR records the scanned network controls.

NetScope performs reconnaissance only. There is no exploitation, no payloads,
no credential attacks, and no detection-evasion tooling — decoys, source
spoofing, packet fragmentation and the paranoid timing templates are rejected
by the argument builder even if reached another way. NSE is limited to the
`safe` category.

### Known limitations

**No authentication.** NetScope is designed for `localhost` and ships without a
login. Anyone who can reach an instance can launch scans from the host it runs
on. Do not expose it to an untrusted network or put it behind a public reverse
proxy without adding authentication yourself.

**Docker containers scan unprivileged.** The backend runs as a non-root user
without `CAP_NET_RAW`, so SYN scans, UDP scans and OS detection are
unavailable. NetScope defaults to TCP connect scans and downgrades those
options transparently rather than failing. On Linux you can opt in via `cap_add`
in `docker-compose.yml`; on Windows and macOS, run the backend natively if you
need them.

**MAC addresses and ARP discovery do not work from a container.** Both require
layer-2 adjacency that a NAT'd container does not have. LAN hosts will show no
MAC address under Docker.

**`127.0.0.1` inside the container is the container.** To scan the machine
hosting Docker, use `host.docker.internal`.

**Rate limiting is per-process and in-memory.** Correct for the single local
instance NetScope targets; a multi-replica deployment would need a shared store.

**No screenshots in the documentation yet.** They are deliberately absent until
they can be captured from a real populated instance rather than mocked up.

**Pre-1.0 schema stability is not guaranteed.** Migrations are provided, but
breaking changes may land between beta releases. If your scan history matters,
back up the Docker volume before upgrading.

### Testing

- 237 backend tests (pytest) covering target validation against injection
  payloads and policy limits, argument construction including a proof that no
  reachable option combination produces a forbidden flag, XML parsing of
  malformed and hostile input, subprocess timeout and cancellation handling,
  the full scan pipeline, every API endpoint, and all four report formats.
- 52 frontend tests (Vitest + Testing Library) covering the dashboard, scan
  creation and its failure modes, results rendering, filtering and sorting, and
  API error states.
- CI runs both suites, lint, typecheck, a production build, migration
  round-trips, and a Docker build with an end-to-end scan smoke test.

### Feedback

This is a first beta and the most useful thing you can do is tell me where it
breaks. [Open an issue](https://github.com/iamgroot400/netscope/issues) with
your OS, whether you are running Docker or local, your nmap version, and — if a
scan misbehaved — the **Command** shown on the scan detail page.

Security issues should go through
[private vulnerability reporting](https://github.com/iamgroot400/netscope/security/advisories/new)
rather than a public issue. See [SECURITY.md](SECURITY.md).

### Disclaimer

NetScope is provided for authorized security testing and education. You are
responsible for ensuring you have permission to scan any system you target. It
reports what nmap observed; it does not test for vulnerabilities and makes no
claim that any service it lists is exploitable.

[0.1.0-beta.1]: https://github.com/iamgroot400/netscope/releases/tag/v0.1.0-beta.1
