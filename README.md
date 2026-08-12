<div align="center">

# NetScope

**Open-source network reconnaissance and visualization.**

A self-hosted dashboard around Nmap. Clone it, run one Docker command, open
`localhost` — every scan runs on your machine and every result stays there.

[![CI](https://github.com/iamgroot400/netscope/actions/workflows/ci.yml/badge.svg)](https://github.com/iamgroot400/netscope/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-3776AB.svg)](https://www.python.org/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-000000.svg)](https://nextjs.org/)

</div>

---

> [!IMPORTANT]
> **Only scan systems you own or have explicit permission to test.** Port
> scanning without authorization is illegal in many jurisdictions regardless of
> intent. NetScope is built for your own machines and networks, lab
> environments you control, and CTF or training targets whose rules permit
> scanning.

## What it is

`nmap -sV 192.168.1.10` gives you a wall of text you read once and lose. NetScope
runs the same scan and keeps the result as something you can search, sort,
visualize, annotate, diff against last week, and export as a report.

It is a **GUI and analysis layer over nmap** — not a replacement for it, and not
a scanner of its own. nmap does the scanning; NetScope handles everything after.

```
nmap  →  XML  →  parser  →  SQLite  →  dashboard · hosts · ports · services
                                       map · history · comparison · reports
```

**Self-hosted and offline by design.** No accounts, no telemetry, no analytics,
no paid APIs, no cloud services, and no server of ours to connect to. NetScope
makes no outbound network requests other than the scans you ask for.

## Features

| | |
|---|---|
| **Scan profiles** | Quick (top 100 ports), Service (top 1000 + version detection), Full TCP (all 65,535), and Custom built from vetted controls |
| **Results** | Per-host port tables with search, filtering, sorting, and service/version detail |
| **Hosts** | Every address aggregated across scans, with OS, MAC, latency and persistent notes |
| **Network map** | Interactive host → port → service graph with zoom, pan and selection |
| **History** | Full scan history with status, duration and one-click re-open |
| **Comparison** | Diff two scans: hosts appeared/disappeared, ports opened/closed, services changed |
| **Reports** | JSON, CSV, HTML and PDF export |
| **Exposure observations** | Flags cleartext and management services found listening — observations, not vulnerability claims |

### What it deliberately does not do

NetScope is a reconnaissance tool and stops there. There is no exploitation, no
payloads, no credential attacks, and no detection-evasion tooling. Decoys
(`-D`), source spoofing (`-S`, `--spoof-mac`), packet fragmentation (`-f`,
`--mtu`) and the paranoid timing templates (`-T0`, `-T1`) are not exposed in the
UI and are **rejected by the argument builder** even if reached another way.
NSE is limited to the `safe` category.

## Setup

Docker is the only thing you need to install. Python, Node.js and nmap all live
inside the containers — you never install them, and nothing is added to your
system PATH.

### 1. Install Docker

<table>
<tr><th>Windows 10/11</th><td>

Download and run **[Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/)**.

The installer enables WSL 2 for you. Accept it, reboot when asked, then launch
Docker Desktop and wait for the whale icon in the system tray to stop animating.

</td></tr>
<tr><th>macOS</th><td>

Download **[Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/)** —
pick the Apple silicon or Intel build to match your machine.

Or with Homebrew: `brew install --cask docker`, then open Docker from
Applications.

</td></tr>
<tr><th>Linux</th><td>

Install **[Docker Engine](https://docs.docker.com/engine/install/)** for your
distribution, then add yourself to the `docker` group so you can run it without
`sudo`:

```bash
sudo usermod -aG docker $USER
newgrp docker
```

</td></tr>
</table>

Confirm Docker is running before continuing:

```bash
docker --version
docker compose version
```

Both should print a version. If either errors, Docker is not installed or the
daemon has not started yet.

### 2. Get NetScope

```bash
git clone https://github.com/iamgroot400/netscope.git
cd netscope
```

No `git`? [Download the ZIP](https://github.com/iamgroot400/netscope/archive/refs/heads/main.zip),
extract it, and open a terminal in the extracted folder.

### 3. Start it

```bash
docker compose up --build
```

The first run builds both images and takes a few minutes — it downloads the
Python and Node base images and installs nmap. Later runs start in seconds.

It is ready once the log output stops scrolling and both services report they
are listening. Leave the terminal open; that is the app running.

### 4. Open it

**<http://localhost:3000>**

That is the whole install.

> [!TIP]
> **Your first scan:** use `host.docker.internal` with the **Quick** profile.
> That is your own computer as seen from inside the container, so authorization
> is not in question and it finishes in seconds.
>
> Do **not** use `127.0.0.1` — inside a container, loopback is the container
> itself, not your machine, and the scan will find nothing.

### Everyday commands

Run these from the `netscope` folder:

| Command | What it does |
|---|---|
| `docker compose up` | Start (after the first build) |
| `docker compose up -d` | Start in the background |
| `docker compose down` | Stop. **Scan results are kept** |
| `docker compose down -v` | Stop and **delete all scan results** |
| `docker compose logs -f` | Watch the logs |
| `docker compose pull && docker compose up --build` | Update after `git pull` |

Stopping with `Ctrl+C` in the foreground works too.

### What gets installed where

Nothing lands on your system except Docker itself:

| | Location |
|---|---|
| Application | Two Docker containers, removed by `docker compose down` |
| Scan results | A Docker volume named `netscope_netscope-data` |
| nmap | Inside the backend container only |
| Ports opened | `3000` and `8000`, bound to `127.0.0.1` — not reachable from your network |

### If something goes wrong

**`docker: command not found`** — Docker is not installed, or the terminal was
open before you installed it. Close and reopen the terminal.

**`Cannot connect to the Docker daemon`** — Docker Desktop is not running.
Launch it and wait for the tray icon to settle. On Linux: `sudo systemctl start docker`.

**`port is already allocated`** — something else is using 3000 or 8000. Stop it,
or change the host side of the mapping in `docker-compose.yml`:

```yaml
ports:
  - "127.0.0.1:3100:3000"   # then open http://localhost:3100
```

**The page loads but says "Cannot reach the NetScope API"** — the backend is
still starting or failed. Check with `docker compose logs backend`.

**"nmap not found" in the top bar** — the backend container did not build
correctly. Rebuild it: `docker compose build --no-cache backend`.

**The build fails downloading packages** — usually a proxy or VPN. Check
Docker Desktop → Settings → Resources → Proxies.

More detail is in the [usage guide](docs/usage.md).

## Screenshots

Screenshots are intentionally absent from this README until they can be taken
from a real populated instance — placeholder or mocked-up product images would
misrepresent what the tool does. Run it against your own network and it will
look like your network.

## Architecture

```mermaid
flowchart LR
    subgraph browser["Your browser"]
        UI["Next.js UI<br/>localhost:3000"]
    end

    subgraph frontend["Frontend container"]
        NEXT["Next.js server<br/>Server Components + /api/backend proxy"]
    end

    subgraph backend["Backend container"]
        API["FastAPI"]
        VAL["Target validator"]
        ARGS["Argument builder"]
        RUN["Subprocess runner"]
        PARSE["XML parser"]
        NMAP["nmap"]
    end

    DB[("SQLite<br/>local volume")]

    UI --> NEXT
    NEXT -->|"internal network"| API
    API --> VAL --> ARGS --> RUN --> NMAP
    NMAP -->|"XML on stdout"| PARSE --> DB
    API --> DB
```

The browser only ever talks to `localhost:3000`. Next.js proxies API calls to
the backend over Docker's internal network, so there is no CORS configuration
to get wrong and only one port to think about.

### Scan pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant F as Next.js
    participant A as FastAPI
    participant W as Scan worker
    participant N as nmap
    participant D as SQLite

    U->>F: Submit target + profile + authorization
    F->>A: POST /api/scans
    A->>A: Validate target (structure, size, allowlist)
    A->>A: Build argv from literals
    A-->>F: 202 Accepted, status "queued"
    A->>W: Dispatch (bounded by a semaphore)
    W->>N: subprocess_exec(argv) — no shell
    N-->>W: XML on stdout (or timeout → kill)
    W->>W: Parse with defusedxml
    W->>D: Persist hosts, ports, services
    U->>F: Poll scan detail
    F->>A: GET /api/scans/{id}
    A-->>U: Results
```

### Data model

```mermaid
erDiagram
    SCAN  ||--o{ HOST    : discovers
    HOST  ||--o{ PORT    : exposes
    PORT  ||--o| SERVICE : "fingerprints (0..1)"
    NOTE  }o--|| ADDRESS : "annotates"

    SCAN {
        string id PK
        string target
        string normalized_target
        enum   profile
        enum   status
        json   custom_options
        string command
        float  duration_seconds
        int    hosts_up
        int    open_ports_total
    }
    HOST {
        string id PK
        string scan_id FK
        string ip_address
        string hostname
        enum   state
        string mac_address
        string os_name
        int    os_accuracy
    }
    PORT {
        string id PK
        string host_id FK
        int    number
        string protocol
        string state
    }
    SERVICE {
        string id PK
        string port_id FK
        string name
        string product
        string version
        string cpe
    }
    NOTE {
        string id PK
        string ip_address
        string body
    }
```

`Note` attaches to an **IP address** rather than a `Host` row: a `Host` is a
point-in-time observation belonging to one scan, but "revisit the HTTP service"
is about the machine and has to survive every rescan.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js 16, React 19, TypeScript | Server Components fetch scan data server-side; no client-side data layer needed |
| Styling | Tailwind CSS v4 | CSS-first tokens; the design system lives in `globals.css` |
| UI primitives | Radix UI + shadcn-style components | Accessible dialogs, selects and tooltips without adopting a whole framework |
| Backend | FastAPI, Python 3.12+ | Async subprocess handling and OpenAPI generation out of the box |
| ORM | SQLAlchemy 2.0 + Alembic | Backend-agnostic models, so PostgreSQL is a URL change |
| Database | SQLite | Zero-setup, single file, entirely local |
| Scanner | nmap | The tool this is a layer over |
| Reports | ReportLab | Pure Python, so the PDF path needs no system libraries |
| XML | defusedxml | Entity-expansion and XXE classes structurally unavailable |
| Tests | pytest, Vitest, Testing Library | |

Fonts are the platform stack — no webfont download, so builds work offline and
the running app makes no third-party requests.

## Running without Docker

Docker is the supported way to run NetScope, and the only setup this README
covers. Running the backend and frontend directly is a development workflow —
it needs Python, Node.js and nmap installed yourself, and it is documented in
[CONTRIBUTING.md](CONTRIBUTING.md#getting-set-up).

The one case where a non-Docker install is worth it as a *user*: SYN scans, UDP
scans and OS detection need raw sockets, which the container does not have.
See [Platform notes](#platform-notes) below.

## Configuration

Every setting is an environment variable — there is no in-app configuration, so
a deployment is fully reproducible.

With Docker, edit the `environment:` block of the `backend` service in
**`docker-compose.yml`**, then restart:

```bash
docker compose up -d
```

[`.env.example`](.env.example) documents every variable. The most relevant:

| Variable | Default | Purpose |
|---|---|---|
| `NETSCOPE_DATABASE_URL` | `sqlite:///./data/netscope.db` | Swap for a `postgresql+psycopg://` URL to use PostgreSQL |
| `NETSCOPE_SCAN_TIMEOUT_SECONDS` | `900` | Wall-clock ceiling per scan; the process is killed on expiry |
| `NETSCOPE_MAX_CONCURRENT_SCANS` | `2` | Scans beyond this queue rather than spawning more processes |
| `NETSCOPE_MAX_CIDR_HOSTS` | `1024` | Largest range accepted, in addresses (`1024` = /22) |
| `NETSCOPE_ALLOWED_TARGET_NETWORKS` | *(empty)* | When set, every target must fall inside these networks |
| `NETSCOPE_ALLOW_PUBLIC_TARGETS` | `true` | Set `false` to restrict the instance to private/lab space |
| `NETSCOPE_ENABLE_PRIVILEGED_SCANS` | `false` | Enables `-sS`, `-sU`, `-O`; needs root or `CAP_NET_RAW` |

The running values are visible in the app under **Settings**.

## Platform notes

### Windows + Docker Desktop

The primary supported setup. Two limitations are inherent to running a Linux
container behind Docker Desktop's NAT, not bugs in NetScope:

- **TCP connect scans work; raw-socket scans do not.** The container runs
  unprivileged, so `-sS`, `-sU` and OS detection are unavailable. NetScope
  defaults to `-sT` and downgrades those options transparently.
- **MAC addresses and ARP discovery will be empty for LAN hosts.** Both need
  layer-2 adjacency, which a NAT'd container does not have.
- **Scanning your own machine:** use `host.docker.internal` rather than
  `127.0.0.1` — inside the container, loopback is the container itself.

If you need SYN scans, OS detection or MAC addresses on Windows, run the
backend natively (see [CONTRIBUTING.md](CONTRIBUTING.md#getting-set-up)) with nmap
installed and `NETSCOPE_ENABLE_PRIVILEGED_SCANS=true` in an elevated terminal.

### Linux

To enable privileged scans in Docker, uncomment `cap_add` in
`docker-compose.yml` and set `NETSCOPE_ENABLE_PRIVILEGED_SCANS=true`:

```yaml
cap_add:
  - NET_RAW
  - NET_ADMIN
```

## API

FastAPI generates interactive docs at <http://localhost:8000/docs> and an
OpenAPI schema at `/openapi.json`.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/scans` | Start a scan (`202 Accepted`; poll for results) |
| `GET` | `/api/scans` | List scans — paginated, filterable, searchable |
| `GET` | `/api/scans/{id}` | Full scan with hosts, ports and services |
| `DELETE` | `/api/scans/{id}` | Delete a scan and everything it recorded |
| `POST` | `/api/scans/{id}/cancel` | Cancel a running scan |
| `GET` | `/api/scans/{a}/compare/{b}` | Diff two scans |
| `GET` | `/api/scans/{id}/export/json` | JSON export |
| `GET` | `/api/scans/{id}/export/csv` | CSV export (one row per port) |
| `GET` | `/api/scans/{id}/report` | Formatted HTML report |
| `GET` | `/api/scans/{id}/report/pdf` | Formatted PDF report |
| `GET` | `/api/hosts` · `/api/hosts/{ip}` | Host inventory and detail |
| `GET`/`POST`/`PUT`/`DELETE` | `/api/hosts/{ip}/notes` | Notes pinned to an address |
| `GET` | `/api/services` | Aggregated service inventory |
| `GET` | `/api/statistics` | Dashboard aggregates |
| `GET` | `/api/graph` | Network map data |
| `GET` | `/api/profiles` · `/api/scanner/status` · `/api/health` | Capability and health |

### Example

```bash
# Start a scan
curl -X POST http://localhost:8000/api/scans \
  -H 'Content-Type: application/json' \
  -d '{"target": "192.168.1.0/24", "profile": "quick", "authorized": true}'

# Poll it
curl http://localhost:8000/api/scans/<scan-id>

# Export when it completes
curl -O -J http://localhost:8000/api/scans/<scan-id>/export/csv
```

`authorized` is required and must be `true`. It records your attestation that
you are permitted to scan the target.

## Testing

```bash
# Backend — 237 tests
cd backend && pytest

# Frontend — 52 tests
cd frontend && npm test

# Lint and types
cd frontend && npm run lint && npm run typecheck
```

Backend coverage includes target validation (injection payloads, policy
limits, allowlists), argument construction (including a test that no reachable
option combination can produce a forbidden flag), XML parsing (malformed input,
XXE, partial results), subprocess handling (timeouts, cancellation, capture),
the full scan pipeline, every API endpoint, and all four report formats.

## Security

Security notes, the threat model, and how to report a vulnerability are in
[SECURITY.md](SECURITY.md). In brief:

- **No shell, ever.** nmap is spawned with `create_subprocess_exec` and an
  argument list. Command strings are never assembled.
- **Closed-set arguments.** No endpoint accepts free-form nmap flags. Custom
  scans are built from typed enums, and a denylist rejects forbidden flags as a
  second layer.
- **Validated targets.** Input must parse as an IP, CIDR or hostname and pass
  policy checks before reaching the scanner.
- **Bounded execution.** Wall-clock timeout with process termination, per-host
  timeout, concurrency limit, and rate limiting on scan creation.
- **Safe XML parsing** via defusedxml.
- **No secrets, no auth, no network exposure by default.** Compose binds both
  ports to `127.0.0.1`.

> [!WARNING]
> NetScope has **no authentication**. It is designed for `localhost`. Do not
> expose it to a network you do not fully trust — anyone who can reach it can
> launch scans from your machine.

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for
development setup, project layout and conventions.

Pull requests that add exploitation, credential-attack or detection-evasion
functionality will be declined — that boundary is what keeps this project
something people can safely learn from.

## Releases

Current release: **v0.1.0-beta.1**. See [CHANGELOG.md](CHANGELOG.md) for what
is in it and the known limitations.

NetScope is pre-1.0, so minor versions may contain breaking changes. Migrations
are provided, but back up the Docker volume before upgrading if your scan
history matters.

## Roadmap

See [ROADMAP.md](ROADMAP.md). Nothing there is required for the tool to be
useful today.

## License

[MIT](LICENSE).

## Disclaimer

NetScope is provided for authorized security testing and education. You are
responsible for ensuring you have permission to scan any system you target. The
authors accept no liability for misuse or for any damage arising from use of
this software.

NetScope reports what nmap observed. It does not test for vulnerabilities and
makes no claim that any service it lists is exploitable.
