<div align="center">

# NetScope

**Open-source network reconnaissance and visualization.**

A self-hosted dashboard around Nmap. Clone it, run one Docker command, open
`localhost` — every scan runs on your machine and every result stays there.

[![CI](https://github.com/iamgroot400/netscope/actions/workflows/ci.yml/badge.svg)](https://github.com/iamgroot400/netscope/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-3776AB.svg)](https://www.python.org/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-000000.svg)](https://nextjs.org/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg)](https://www.docker.com/)

</div>

---

> [!IMPORTANT]
> **Only scan systems you own or have explicit permission to test.** Port
> scanning without authorization is illegal in many jurisdictions regardless of
> intent, and regardless of whether any damage occurs. NetScope is built for
> your own machines and networks, lab environments you control, and CTF or
> training targets whose rules permit scanning.

## Contents

- [What it is](#what-it-is)
- [Features](#features)
- [Setup](#setup) — [Windows](#windows-1011) · [macOS](#macos) · [Linux](#linux)
- [Your first scan](#your-first-scan)
- [Everyday commands](#everyday-commands)
- [What works on which platform](#what-works-on-which-platform)
- [Configuration](#configuration)
- [Using NetScope](#using-netscope)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Tech stack](#tech-stack)
- [API](#api)
- [Testing](#testing)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Running without Docker](#running-without-docker)
- [Contributing](#contributing)

---

## What it is

`nmap -sV 192.168.1.10` gives you a wall of text you read once and lose.
NetScope runs the same scan and keeps the result as something you can search,
sort, visualize, annotate, diff against last week, and export as a report.

It is a **GUI and analysis layer over nmap** — not a replacement for it, and not
a scanner of its own. nmap does the scanning; NetScope handles everything after.

```
nmap  →  XML  →  parser  →  SQLite  →  dashboard · hosts · ports · services
                                       map · history · comparison · reports
```

**Self-hosted and offline by design.** No accounts, no telemetry, no analytics,
no paid APIs, no cloud services, and no server of ours to connect to. NetScope
makes no outbound network request other than the scans you explicitly ask for.

### Who it is for

- Learning networking or security, and wanting to *see* what a scan found
- Working through Hack The Box, TryHackMe or CTF boxes and needing to keep
  notes per target across sessions
- Auditing your own home or lab network and tracking what changes
- Anyone who has ever lost an nmap result in scrollback

## Features

| | |
|---|---|
| **Scan profiles** | Quick (top 100 ports), Service (top 1000 + version detection), Full TCP (all 65,535), and Custom built from vetted controls |
| **Live progress** | Elapsed time while a scan runs, with cancellation |
| **Results** | Per-host port tables with search, filtering by state and service, and sortable columns |
| **Hosts** | Every address aggregated across scans, with OS, MAC, vendor, latency and persistent notes |
| **Notes** | Pinned to the address, not the scan, so they survive every rescan |
| **Network map** | Interactive host → port → service graph with zoom, pan and click-to-inspect |
| **History** | Full scan history with status, duration, search and filtering |
| **Comparison** | Diff two scans: hosts appeared/disappeared, ports opened/closed, services changed |
| **Reports** | JSON, CSV, HTML and PDF export, all rendered from the same data |
| **Exposure observations** | Flags cleartext and management services found listening — observations, not vulnerability claims |
| **Transparency** | The exact nmap command behind every scan is shown and copyable |

### What it deliberately does not do

NetScope is a reconnaissance tool and stops there. There is no exploitation, no
payloads, no credential attacks, and no detection-evasion tooling.

Decoys (`-D`), source spoofing (`-S`, `--spoof-mac`), packet fragmentation
(`-f`, `--mtu`), bad checksums and the paranoid timing templates (`-T0`, `-T1`)
are not exposed in the UI and are **rejected by the argument builder** even if
reached another way. NSE is limited to the `safe` category — `exploit`, `vuln`,
`brute`, `dos`, `intrusive` and `malware` categories are blocked.

---

# Setup

**Docker is the only thing you need to install.** Python, Node.js and nmap all
live inside the containers — you never install them, and nothing is added to
your system PATH.

Pick your operating system below. Each walkthrough is complete on its own.

- [Windows 10/11](#windows-1011)
- [macOS](#macos)
- [Linux](#linux)

---

## Windows 10/11

**Requirements**

| | |
|---|---|
| OS | Windows 10 64-bit (build 19045+) or Windows 11 |
| Virtualization | Enabled in BIOS/UEFI — most machines have this on already |
| Disk | ~3 GB for the images |
| RAM | 4 GB free recommended |

### Step 1 — Enable WSL 2

Docker Desktop runs its Linux containers inside WSL 2. Open **PowerShell as
Administrator** and run:

```powershell
wsl --install
```

Reboot when it asks. If WSL is already installed, make sure it is up to date:

```powershell
wsl --update
```

> If `wsl --install` reports that virtualization is disabled, enable
> **Intel VT-x** / **AMD-V** in your BIOS. The setting is usually under
> *Advanced* or *CPU Configuration*.

### Step 2 — Install Docker Desktop

Download and run the installer:

**<https://docs.docker.com/desktop/install/windows-install/>**

Accept the default options — in particular leave **"Use WSL 2 instead of
Hyper-V"** ticked. Reboot if prompted.

Then launch **Docker Desktop** from the Start menu and wait for the whale icon
in the system tray to stop animating. Docker is not usable until it does.

> Docker Desktop does not start automatically on boot unless you enable it in
> **Settings → General → Start Docker Desktop when you sign in**. If you skip
> that, launch it manually before using NetScope.

### Step 3 — Verify Docker works

Open **PowerShell** (normal, not admin) and run:

```powershell
docker --version
docker compose version
docker run --rm hello-world
```

All three should succeed. The last one downloads a tiny image and prints a
confirmation message — if it works, your Docker installation is sound.

### Step 4 — Get and run NetScope

```powershell
git clone https://github.com/iamgroot400/netscope.git
cd netscope
docker compose up --build
```

No `git`? [Download the ZIP](https://github.com/iamgroot400/netscope/archive/refs/heads/main.zip),
extract it, then `cd` into the extracted folder in PowerShell.

The first run builds both images and takes a few minutes. Later runs start in
seconds.

### Step 5 — Open it

**<http://localhost:3000>**

### Windows notes

- **Windows Defender may prompt** the first time Docker sets up networking.
  Allow it on private networks.
- **Scan your own PC with `host.docker.internal`**, not `127.0.0.1`. Inside the
  container, loopback is the container itself.
- **Limit WSL memory** if Docker feels heavy. Create `C:\Users\<you>\.wslconfig`:

  ```ini
  [wsl2]
  memory=4GB
  processors=2
  ```

  Then `wsl --shutdown` and restart Docker Desktop.
- **Scan data lives in a Docker volume** managed by WSL, not in your project
  folder. `docker compose down -v` is what deletes it.
- SYN scans, UDP scans and OS detection are unavailable — see
  [what works where](#what-works-on-which-platform).

---

## macOS

**Requirements**

| | |
|---|---|
| OS | Whatever Docker Desktop currently requires — [check the requirements](https://docs.docker.com/desktop/install/mac-install/#system-requirements) |
| Chip | Apple silicon or Intel |
| Disk | ~3 GB for the images |
| RAM | 4 GB free recommended |

### Step 1 — Install Docker Desktop

**Option A — download the installer** (recommended)

**<https://docs.docker.com/desktop/install/mac-install/>**

Make sure you pick the build matching your chip:

- **Apple silicon** — for M1, M2, M3, M4
- **Intel chip** — for pre-2020 Macs

Not sure? Click the Apple menu → **About This Mac**. "Chip: Apple M…" means
Apple silicon.

Open the `.dmg`, drag **Docker** to Applications, then launch it from
Applications. Approve the privileged-helper prompt when macOS asks.

**Option B — Homebrew**

```bash
brew install --cask docker
```

Homebrew installs the app but does not start it. Open **Docker** from
Applications once before continuing.

### Step 2 — Verify Docker works

Wait for the whale icon in the menu bar to stop animating, then in **Terminal**:

```bash
docker --version
docker compose version
docker run --rm hello-world
```

### Step 3 — Get and run NetScope

```bash
git clone https://github.com/iamgroot400/netscope.git
cd netscope
docker compose up --build
```

macOS ships with `git` via the Xcode command line tools; if prompted to install
them, accept.

### Step 4 — Open it

**<http://localhost:3000>**

### macOS notes

- **No Rosetta needed.** The base images (`python:3.12-slim`, `node:22-alpine`)
  are multi-architecture, so building on Apple silicon produces native `arm64`
  images with no emulation.
- **Scan your own Mac with `host.docker.internal`**, not `127.0.0.1`.
- **Adjust resources** in Docker Desktop → **Settings → Resources** if the VM
  feels heavy. 2 CPUs and 4 GB is plenty for NetScope.
- SYN scans, UDP scans and OS detection are unavailable — see
  [what works where](#what-works-on-which-platform).

---

## Linux

Linux is the only platform where NetScope can use the **full** nmap feature
set, because the container can be granted raw-socket capabilities.

**Requirements**

| | |
|---|---|
| OS | Any 64-bit distribution with systemd |
| Disk | ~3 GB for the images |
| Privileges | `sudo` for the Docker install |

### Step 1 — Install Docker Engine

Pick your distribution. These follow Docker's official instructions.

**Ubuntu / Debian / Linux Mint / Pop!\_OS**

```bash
# Remove any distro-packaged Docker first
sudo apt remove docker docker-engine docker.io containerd runc 2>/dev/null

# Install from Docker's official repository
curl -fsSL https://get.docker.com | sudo sh
```

**Fedora / RHEL / Rocky / Alma**

```bash
sudo dnf -y install dnf-plugins-core
sudo dnf config-manager --add-repo https://download.docker.com/linux/fedora/docker-ce.repo
sudo dnf -y install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

**Arch / Manjaro / EndeavourOS**

```bash
sudo pacman -S docker docker-compose
```

**Other distributions**

Follow Docker's official guide for yours:
**<https://docs.docker.com/engine/install/>**

Make sure you get the **Compose v2 plugin** (`docker-compose-plugin`), not the
old standalone `docker-compose` binary — every command in this README uses the
`docker compose` form.

### Step 2 — Start Docker and add yourself to the group

```bash
sudo systemctl enable --now docker

# Run docker without sudo
sudo usermod -aG docker $USER
newgrp docker
```

> The `usermod` change applies to new login sessions. `newgrp docker` applies it
> to the current shell; otherwise log out and back in.

### Step 3 — Verify Docker works

```bash
docker --version
docker compose version
docker run --rm hello-world
```

If `hello-world` fails with a permission error, the group change has not taken
effect yet — log out and back in.

> **`docker compose` not found?** Some distributions still ship only the old
> standalone `docker-compose`. Install the plugin:
> `sudo apt install docker-compose-plugin` (or the equivalent). Every command in
> this README uses the modern `docker compose` form.

### Step 4 — Get and run NetScope

```bash
git clone https://github.com/iamgroot400/netscope.git
cd netscope
docker compose up --build
```

### Step 5 — Open it

**<http://localhost:3000>**

### Optional — enable full scanning capability

SYN scans, UDP scans and OS detection need raw sockets. On Linux you can grant
them. Edit `docker-compose.yml`, uncomment the `cap_add` block on the `backend`
service, and flip the flag:

```yaml
    environment:
      NETSCOPE_ENABLE_PRIVILEGED_SCANS: "true"   # was "false"

    cap_add:
      - NET_RAW
      - NET_ADMIN
```

Then restart:

```bash
docker compose up -d --force-recreate backend
```

**For MAC addresses and ARP discovery on your LAN**, the container also needs
to be on the host's network. Replace the backend's `ports:` block with:

```yaml
    network_mode: host
```

This is **Linux only** — it has no effect on Docker Desktop — and it means the
backend binds directly to the host's port 8000 rather than being mapped.

> [!CAUTION]
> `network_mode: host` removes the container's network isolation, and
> `NET_RAW` lets it craft raw packets. Both are reasonable on a machine you
> control for a tool you are running deliberately. Do not combine them with
> exposing NetScope beyond localhost.

### Linux notes

- **Rootless Docker cannot grant `NET_RAW`.** If you use rootless mode, scans
  stay unprivileged.
- **Scan your own machine** with `host.docker.internal` (Compose maps it for
  you) or, with `network_mode: host`, plain `127.0.0.1`.

---

## Your first scan

1. Open <http://localhost:3000> and click **New scan**.
2. Target: **`host.docker.internal`** — that is your own computer as seen from
   inside the container, so authorization is not in question.
3. Profile: **Quick**.
4. Tick the authorization checkbox and press **Start scan**.

It finishes in seconds and shows whatever your machine has listening.

> [!TIP]
> Do **not** use `127.0.0.1` under Docker. Inside a container, loopback is the
> container itself — the scan will succeed and find nothing.

Ready for more? Try your local network, e.g. `192.168.1.0/24`. Find your subnet
with `ipconfig` (Windows) or `ip addr` (macOS/Linux).

## Everyday commands

Run these from the `netscope` folder:

| Command | What it does |
|---|---|
| `docker compose up` | Start (after the first build) |
| `docker compose up -d` | Start in the background |
| `docker compose down` | Stop. **Scan results are kept** |
| `docker compose down -v` | Stop and **delete all scan results** |
| `docker compose logs -f` | Follow the logs |
| `docker compose logs backend` | Backend logs only — the useful ones when a scan misbehaves |
| `docker compose ps` | Show what is running |
| `docker compose restart backend` | Restart after a config change |

Stopping with `Ctrl+C` in the foreground works too.

### Updating

```bash
git pull
docker compose up --build -d
```

Your scan history is in a Docker volume and survives the rebuild.

### Uninstalling

```bash
docker compose down -v          # stop and delete the scan database
docker image rm netscope-backend netscope-frontend
cd .. && rm -rf netscope        # remove the source
```

Docker itself is uninstalled through your OS package manager or, on
Windows/macOS, by uninstalling Docker Desktop.

### What gets installed where

Nothing lands on your system except Docker itself:

| | Location |
|---|---|
| Application | Two Docker containers, removed by `docker compose down` |
| Scan results | A Docker volume named `netscope_netscope-data` |
| nmap | Inside the backend container only |
| Ports opened | `3000` and `8000`, bound to `127.0.0.1` — not reachable from your network |

---

## What works on which platform

Every limitation below is inherent to running a Linux container behind a NAT,
not a bug in NetScope. When an option is unavailable, NetScope downgrades the
scan transparently and tells you in the UI rather than failing.

| Capability | Windows | macOS | Linux | Linux + `NET_RAW` | Native install |
|---|:--:|:--:|:--:|:--:|:--:|
| TCP connect scan (`-sT`) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Service & version detection (`-sV`) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Safe NSE scripts | ✅ | ✅ | ✅ | ✅ | ✅ |
| Scan hosts on your LAN | ✅ | ✅ | ✅ | ✅ | ✅ |
| Scan the machine itself | via `host.docker.internal` | via `host.docker.internal` | via `host.docker.internal` | ✅ | ✅ |
| SYN scan (`-sS`) | ❌ | ❌ | ❌ | ✅ | ✅ as root |
| UDP scan (`-sU`) | ❌ | ❌ | ❌ | ✅ | ✅ as root |
| OS detection (`-O`) | ❌ | ❌ | ❌ | ✅ | ✅ as root |
| MAC address & vendor | ❌ | ❌ | ❌ | ✅ with `network_mode: host` | ✅ |
| ARP host discovery | ❌ | ❌ | ❌ | ✅ with `network_mode: host` | ✅ |

If you need the bottom rows on Windows or macOS, run the backend natively — see
[Running without Docker](#running-without-docker).

---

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
| `NETSCOPE_HOST_TIMEOUT_SECONDS` | `300` | Per-host limit, so one dead host cannot stall a sweep |
| `NETSCOPE_MAX_CONCURRENT_SCANS` | `2` | Scans beyond this queue rather than spawning more processes |
| `NETSCOPE_MAX_CIDR_HOSTS` | `1024` | Largest range accepted, in addresses (`1024` = /22) |
| `NETSCOPE_ALLOWED_TARGET_NETWORKS` | *(empty)* | When set, every target must fall inside these networks |
| `NETSCOPE_ALLOW_PUBLIC_TARGETS` | `true` | Set `false` to restrict the instance to private/lab space |
| `NETSCOPE_ENABLE_PRIVILEGED_SCANS` | `false` | Enables `-sS`, `-sU`, `-O`; needs root or `CAP_NET_RAW` |

The running values are visible in the app under **Settings**.

### Locking an instance down

To guarantee an instance can only ever touch your lab:

```yaml
NETSCOPE_ALLOWED_TARGET_NETWORKS: "192.168.1.0/24,10.10.10.0/24"
NETSCOPE_ALLOW_PUBLIC_TARGETS: "false"
```

With an allowlist set, hostnames are refused outright — their resolution cannot
be checked against the list, so NetScope declines rather than guessing.

---

## Using NetScope

A full walkthrough is in the [usage guide](docs/usage.md). The short version:

**Choosing a profile**

| Profile | Use it when |
|---|---|
| **Quick** | First look at an unfamiliar host or range |
| **Service** | You need to know *what* is listening, not just that something is |
| **Full TCP** | You need certainty nothing was missed — budget 10–60 min per host |
| **Custom** | The host ignores pings, or you want specific ports or gentler timing |

**Reading port states**

| State | Meaning |
|---|---|
| **open** | Something is listening and accepted the connection |
| **filtered** | No response — a firewall dropped the probe. NetScope cannot tell what is behind it |
| **closed** | The host responded, but nothing is listening there |

**Exposure observations** flag patterns worth a second look — cleartext
protocols, exposed management services, hosts with a broad surface. They are
*observations, not vulnerability findings*: NetScope never probes for
exploitability.

## Screenshots

Screenshots are intentionally absent until they can be taken from a real
populated instance — placeholder or mocked-up product images would misrepresent
what the tool does. Run it against your own network and it will look like your
network.

---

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

More detail, including the trade-offs behind each decision, is in
[docs/architecture.md](docs/architecture.md).

## Project structure

```
netscope/
├── backend/
│   ├── app/
│   │   ├── api/routes/      HTTP endpoints — thin; they call repositories
│   │   ├── core/            Logging, rate limiting
│   │   ├── reports/         JSON/CSV/HTML/PDF generation
│   │   ├── repositories/    All database queries
│   │   ├── scanner/         targets → profiles → runner → parser → orchestrator
│   │   ├── config.py        Every setting, from the environment
│   │   ├── models.py        SQLAlchemy models
│   │   └── schemas.py       Pydantic contracts (the published API)
│   ├── alembic/             Migrations
│   ├── tests/               239 tests
│   └── Dockerfile           Python + nmap
├── frontend/
│   ├── src/
│   │   ├── app/             Next.js App Router pages
│   │   ├── components/      ui/ primitives + feature components
│   │   ├── lib/             api.ts (server), client.ts (browser), format.ts
│   │   └── types/api.ts     Mirrors backend/app/schemas.py
│   └── Dockerfile           Multi-stage, standalone output
├── docs/                    Architecture and usage guides
├── .github/workflows/       CI
└── docker-compose.yml
```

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

---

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
# Backend — 239 tests
cd backend && pytest

# Frontend — 52 tests
cd frontend && npm test

# Lint and types
cd frontend && npm run lint && npm run typecheck
cd backend  && ruff check . && ruff format --check .
```

Backend coverage includes target validation (injection payloads, policy limits,
allowlists), argument construction (including a test that no reachable option
combination can produce a forbidden flag), XML parsing (malformed input, XXE,
partial results), subprocess handling (timeouts, cancellation, capture), the
full scan pipeline, every API endpoint, and all four report formats.

CI additionally runs a production build, migration round-trips, and a Docker
build with an end-to-end scan smoke test.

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
- **CSV exports sanitised** against spreadsheet formula injection.
- **No secrets, no auth, no network exposure by default.** Compose binds both
  ports to `127.0.0.1`.

> [!WARNING]
> NetScope has **no authentication**. It is designed for `localhost`. Do not
> expose it to a network you do not fully trust — anyone who can reach it can
> launch scans from your machine.

---

## Troubleshooting

**`docker: command not found`**
Docker is not installed, or the terminal was open before you installed it.
Close and reopen the terminal.

**`Cannot connect to the Docker daemon`**
Docker is not running. Launch Docker Desktop (Windows/macOS) and wait for the
tray icon to settle, or `sudo systemctl start docker` (Linux).

**`permission denied while trying to connect to the Docker daemon` (Linux)**
You are not in the `docker` group yet. Run `sudo usermod -aG docker $USER`, then
log out and back in.

**`port is already allocated`**
Something else is using 3000 or 8000. Stop it, or change the host side of the
mapping in `docker-compose.yml`:

```yaml
ports:
  - "127.0.0.1:3100:3000"   # then open http://localhost:3100
```

**The page loads but says "Cannot reach the NetScope API"**
The backend is still starting or has failed. Check with
`docker compose logs backend`.

**"nmap not found" in the top bar**
The backend image did not build correctly. Rebuild it:
`docker compose build --no-cache backend`.

**A scan finds nothing on `127.0.0.1`**
Expected under Docker — that is the container's own loopback. Use
`host.docker.internal`.

**Everything shows as `filtered`**
A firewall is dropping the probes. Try a Custom scan with *Skip host discovery*
enabled.

**A host you know is up shows as down**
It is not replying to discovery probes. Use *Skip host discovery* (`-Pn`).

**Scan timed out**
The range or port set was too large for the budget. Narrow the range, use a
faster profile, or raise `NETSCOPE_SCAN_TIMEOUT_SECONDS`.

**The build fails downloading packages**
Usually a proxy or VPN. Check Docker Desktop → **Settings → Resources →
Proxies**.

**WSL 2 errors on Windows**
Run `wsl --update`, then `wsl --shutdown`, then restart Docker Desktop.

More detail is in the [usage guide](docs/usage.md).

---

## Running without Docker

Docker is the supported way to run NetScope. Running the backend and frontend
directly is a development workflow — it needs Python 3.12+, Node.js 20.9+ and
nmap installed yourself, and it is documented in
[CONTRIBUTING.md](CONTRIBUTING.md#getting-set-up).

The one case where a native install is worth it as a *user*: SYN scans, UDP
scans and OS detection need raw sockets, which the container does not have on
Windows or macOS.

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for
development setup, project layout and conventions.

Pull requests that add exploitation, credential-attack or detection-evasion
functionality will be declined — that boundary is what keeps this project
something people can safely learn from.

## Releases

Current release: **v0.1.0-beta.1**. See [CHANGELOG.md](CHANGELOG.md) for what is
in it and the known limitations.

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
