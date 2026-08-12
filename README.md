\<div *align*="center">

**# NetScope**

**\*\*Open-source network reconnaissance and visualization.\*\***

A self-hosted dashboard around nmap. Clone it, run it with Docker, open
\`localhost\` — every scan runs on your machine and every result stays there.

[![CI]\(https\://github.com/iamgroot400/netscope/actions/workflows/ci.yml/badge.svg)]\(https\://github.com/iamgroot400/netscope/actions/workflows/ci.yml)
[![License: MIT]\(https\://img.shields.io/badge/License-MIT-blue.svg)]\(LICENSE)
[![Python 3.12+]\(https\://img.shields.io/badge/python-3.12+-3776AB.svg)]\(https\://www\.python.org/)
[![Next.js 16]\(https\://img.shields.io/badge/Next.js-16-000000.svg)]\(https\://nextjs.org/)

\</div>

**---**

\> [!IMPORTANT]
\> **\*\*Only scan systems you own or have explicit permission to test.\*\*** Port
\> scanning without authorization is illegal in many jurisdictions regardless of
\> intent. NetScope is built for your own machines and networks, lab
\> environments you control, and CTF or training targets whose rules permit
\> scanning.

**## What it is**

\`nmap -sV 192.168.1.10\` gives you a wall of text you read once and lose. NetScope
runs the same scan and keeps the result as something you can search, sort,
visualize, annotate, diff against last week, and export as a report.

It is a **\*\*GUI and analysis layer over nmap\*\*** — not a replacement for it, and not
a scanner of its own. nmap does the scanning; NetScope handles everything after.

\`\`\`
nmap  →  XML  →  parser  →  SQLite  →  dashboard · hosts · ports · services
                                       map · history · comparison · reports
\`\`\`

\*\*Self-hosted and offline by design.\*\* No accounts, no telemetry, no analytics,
no paid APIs, no cloud services, and no server of ours to connect to. NetScope
makes no outbound network requests other than the scans you ask for.

\## Features

\| | |
\|---|---|
\| \*\*Scan profiles\*\* | Quick (top 100 ports), Service (top 1000 + version detection), Full TCP (all 65,535), and Custom built from vetted controls |
\| \*\*Results\*\* | Per-host port tables with search, filtering, sorting, and service/version detail |
\| \*\*Hosts\*\* | Every address aggregated across scans, with OS, MAC, latency and persistent notes |
\| \*\*Network map\*\* | Interactive host → port → service graph with zoom, pan and selection |
\| \*\*History\*\* | Full scan history with status, duration and one-click re-open |
\| \*\*Comparison\*\* | Diff two scans: hosts appeared/disappeared, ports opened/closed, services changed |
\| \*\*Reports\*\* | JSON, CSV, HTML and PDF export |
\| \*\*Exposure observations\*\* | Flags cleartext and management services found listening — observations, not vulnerability claims |

\### What it deliberately does not do

NetScope is a reconnaissance tool and stops there. There is no exploitation, no
payloads, no credential attacks, and no detection-evasion tooling. Decoys
(\`-D\`), source spoofing (\`-S\`, \`--spoof-mac\`), packet fragmentation (\`-f\`,
\`--mtu\`) and the paranoid timing templates (\`-T0\`, \`-T1\`) are not exposed in the
UI and are \*\*rejected by the argument builder\*\* even if reached another way.
NSE is limited to the \`safe\` category.

\## Quick start — Docker

**This is the recommended way to run NetScope.**

You do **not** need to install Python, Node.js, nmap, npm, or any frontend/backend
dependencies on your machine. Everything required to run NetScope is built into
the Docker containers.

### Requirements

- Docker Desktop on Windows/macOS
- Docker Engine + Docker Compose on Linux

### Run NetScope

Clone the repository and enter the project folder:

```bash
git clone https://github.com/iamgroot400/netscope.git
cd netscope
```

Then run one command:

```bash
docker compose up --build
```

That's it. Docker builds the frontend and backend containers, installs their
dependencies, starts the services, and provides the nmap environment.

Open **<http://localhost:3000>** in your browser.

The API and OpenAPI documentation are available at
**<http://localhost:8000/docs>**.

### Stop NetScope

Press `Ctrl+C`, or from another terminal run:

```bash
docker compose down
```

Scan history is stored in a Docker volume and survives normal container
restarts. To remove the containers **and** all stored scan data:

```bash
docker compose down -v
```

### Start again later

After the first build, you can simply run:

```bash
docker compose up
```

Use `--build` again whenever you change the Dockerfiles or dependencies.

> **In short:** clone → `cd netscope` → `docker compose up --build` → open
> `http://localhost:3000`.

\> [!TIP]
\> First scan to try: \`127.0.0.1\` with the \*\*Quick\*\* profile. It is your own
\> machine, so authorization is not in question.

\## Screenshots

Screenshots are intentionally absent from this README until they can be taken
from a real populated instance — placeholder or mocked-up product images would
misrepresent what the tool does. Run it against your own network and it will
look like your network.

\## Architecture

\`\`\`mermaid
flowchart LR
    subgraph browser["Your browser"]
        UI["Next.js UI\<br/>localhost:3000"]
    end

    subgraph frontend["Frontend container"]
        NEXT["Next.js server\<br/>Server Components + /api/backend proxy"]
    end

    subgraph backend["Backend container"]
        API["FastAPI"]
        VAL["Target validator"]
        ARGS["Argument builder"]
        RUN["Subprocess runner"]
        PARSE["XML parser"]
        NMAP["nmap"]
    end

    DB[("SQLite\<br/>local volume")]

    UI --> NEXT
    NEXT -->|"internal network"| API
    API --> VAL --> ARGS --> RUN --> NMAP
    NMAP -->|"XML on stdout"| PARSE --> DB
    API --> DB
\`\`\`

The browser only ever talks to \`localhost:3000\`. Next.js proxies API calls to
the backend over Docker's internal network, so there is no CORS configuration
to get wrong and only one port to think about.

\### Scan pipeline

\`\`\`mermaid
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
    W->>N: subprocess\_exec(argv) — no shell
    N-->>W: XML on stdout (or timeout → kill)
    W->>W: Parse with defusedxml
    W->>D: Persist hosts, ports, services
    U->>F: Poll scan detail
    F->>A: GET /api/scans/{id}
    A-->>U: Results
\`\`\`

\### Data model

\`\`\`mermaid
erDiagram
    SCAN  ||--o{ HOST    : discovers
    HOST  ||--o{ PORT    : exposes
    PORT  ||--o| SERVICE : "fingerprints (0..1)"
    NOTE  }o--|| ADDRESS : "annotates"

    SCAN {
        string id PK
        string target
        string normalized\_target
        enum   profile
        enum   status
        json   custom\_options
        string command
        float  duration\_seconds
        int    hosts\_up
        int    open\_ports\_total
    }
    HOST {
        string id PK
        string scan\_id FK
        string ip\_address
        string hostname
        enum   state
        string mac\_address
        string os\_name
        int    os\_accuracy
    }
    PORT {
        string id PK
        string host\_id FK
        int    number
        string protocol
        string state
    }
    SERVICE {
        string id PK
        string port\_id FK
        string name
        string product
        string version
        string cpe
    }
    NOTE {
        string id PK
        string ip\_address
        string body
    }
\`\`\`

\`Note\` attaches to an \*\*IP address\*\* rather than a \`Host\` row: a \`Host\` is a
point-in-time observation belonging to one scan, but "revisit the HTTP service"
is about the machine and has to survive every rescan.

\## Tech stack

\| Layer | Choice | Why |
\|---|---|---|
\| Frontend | Next.js 16, React 19, TypeScript | Server Components fetch scan data server-side; no client-side data layer needed |
\| Styling | Tailwind CSS v4 | CSS-first tokens; the design system lives in \`globals.css\` |
\| UI primitives | Radix UI + shadcn-style components | Accessible dialogs, selects and tooltips without adopting a whole framework |
\| Backend | FastAPI, Python 3.12+ | Async subprocess handling and OpenAPI generation out of the box |
\| ORM | SQLAlchemy 2.0 + Alembic | Backend-agnostic models, so PostgreSQL is a URL change |
\| Database | SQLite | Zero-setup, single file, entirely local |
\| Scanner | nmap | The tool this is a layer over |
\| Reports | ReportLab | Pure Python, so the PDF path needs no system libraries |
\| XML | defusedxml | Entity-expansion and XXE classes structurally unavailable |
\| Tests | pytest, Vitest, Testing Library | |

Fonts are the platform stack — no webfont download, so builds work offline and
the running app makes no third-party requests.

\## Local development (optional)

Docker is the recommended and supported install path for running NetScope.
Only use the following setup if you are actively developing the frontend or
backend outside Docker.

\*\*Requirements:\*\* Python 3.12+, Node.js 20.9+, and nmap on your PATH.

\<details>
\<summary>\<b>Installing nmap\</b>\</summary>

\| Platform | Command |
\|---|---|
\| Windows | Download the installer from [nmap.org/download]\(https\://nmap.org/download#windows) — or \`winget install Insecure.Nmap\` |
\| macOS | \`brew install nmap\` |
\| Debian/Ubuntu | \`sudo apt install nmap\` |
\| Fedora | \`sudo dnf install nmap\` |
\| Arch | \`sudo pacman -S nmap\` |

NetScope runs fine without nmap installed — it serves stored results and tells
you plainly that scanning is unavailable, rather than failing at submit time.

\</details>

\### Backend

\`\`\`bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main\:app --reload --port 8000
\`\`\`

\### Frontend

\`\`\`bash
cd frontend
npm install
npm run dev
\`\`\`

The dev server proxies to \`http\://127.0.0.1:8000\` by default. Point it
elsewhere with \`NETSCOPE\_API\_URL\`.

\## Environment variables

Every setting is an environment variable — there is no in-app configuration, so
a deployment is fully reproducible. See [\`.env.example\`]\(.env.example) for the
annotated list. The most relevant:

\| Variable | Default | Purpose |
\|---|---|---|
\| \`NETSCOPE\_DATABASE\_URL\` | \`sqlite:///./data/netscope.db\` | Swap for a \`postgresql+psycopg://\` URL to use PostgreSQL |
\| \`NETSCOPE\_SCAN\_TIMEOUT\_SECONDS\` | \`900\` | Wall-clock ceiling per scan; the process is killed on expiry |
\| \`NETSCOPE\_MAX\_CONCURRENT\_SCANS\` | \`2\` | Scans beyond this queue rather than spawning more processes |
\| \`NETSCOPE\_MAX\_CIDR\_HOSTS\` | \`1024\` | Largest range accepted, in addresses (\`1024\` = /22) |
\| \`NETSCOPE\_ALLOWED\_TARGET\_NETWORKS\` | \*(empty)\* | When set, every target must fall inside these networks |
\| \`NETSCOPE\_ALLOW\_PUBLIC\_TARGETS\` | \`true\` | Set \`false\` to restrict the instance to private/lab space |
\| \`NETSCOPE\_ENABLE\_PRIVILEGED\_SCANS\` | \`false\` | Enables \`-sS\`, \`-sU\`, \`-O\`; needs root or \`CAP\_NET\_RAW\` |

The running values are visible in the app under \*\*Settings\*\*.

\## Platform notes

\### Windows + Docker Desktop

The primary supported setup. Two limitations are inherent to running a Linux
container behind Docker Desktop's NAT, not bugs in NetScope:

\- \*\*TCP connect scans work; raw-socket scans do not.\*\* The container runs
  unprivileged, so \`-sS\`, \`-sU\` and OS detection are unavailable. NetScope
  defaults to \`-sT\` and downgrades those options transparently.
\- \*\*MAC addresses and ARP discovery will be empty for LAN hosts.\*\* Both need
  layer-2 adjacency, which a NAT'd container does not have.
\- \*\*Scanning your own machine:\*\* use \`host.docker.internal\` rather than
  \`127.0.0.1\` — inside the container, loopback is the container itself.

If you need SYN scans, OS detection or MAC addresses on Windows, run the
backend natively (see [Local development]\(#local-development)) with nmap
installed and \`NETSCOPE\_ENABLE\_PRIVILEGED\_SCANS=true\` in an elevated terminal.

\### Linux

To enable privileged scans in Docker, uncomment \`cap\_add\` in
\`docker-compose.yml\` and set \`NETSCOPE\_ENABLE\_PRIVILEGED\_SCANS=true\`:

\`\`\`yaml
cap\_add:
  - NET\_RAW
  - NET\_ADMIN
\`\`\`

\## API

FastAPI generates interactive docs at \<http\://localhost:8000/docs> and an
OpenAPI schema at \`/openapi.json\`.

\| Method | Endpoint | Description |
\|---|---|---|
\| \`POST\` | \`/api/scans\` | Start a scan (\`202 Accepted\`; poll for results) |
\| \`GET\` | \`/api/scans\` | List scans — paginated, filterable, searchable |
\| \`GET\` | \`/api/scans/{id}\` | Full scan with hosts, ports and services |
\| \`DELETE\` | \`/api/scans/{id}\` | Delete a scan and everything it recorded |
\| \`POST\` | \`/api/scans/{id}/cancel\` | Cancel a running scan |
\| \`GET\` | \`/api/scans/{a}/compare/{b}\` | Diff two scans |
\| \`GET\` | \`/api/scans/{id}/export/json\` | JSON export |
\| \`GET\` | \`/api/scans/{id}/export/csv\` | CSV export (one row per port) |
\| \`GET\` | \`/api/scans/{id}/report\` | Formatted HTML report |
\| \`GET\` | \`/api/scans/{id}/report/pdf\` | Formatted PDF report |
\| \`GET\` | \`/api/hosts\` · \`/api/hosts/{ip}\` | Host inventory and detail |
\| \`GET\`/\`POST\`/\`PUT\`/\`DELETE\` | \`/api/hosts/{ip}/notes\` | Notes pinned to an address |
\| \`GET\` | \`/api/services\` | Aggregated service inventory |
\| \`GET\` | \`/api/statistics\` | Dashboard aggregates |
\| \`GET\` | \`/api/graph\` | Network map data |
\| \`GET\` | \`/api/profiles\` · \`/api/scanner/status\` · \`/api/health\` | Capability and health |

\### Example

\`\`\`bash
\# Start a scan
curl -X POST http\://localhost:8000/api/scans \\
  -H 'Content-Type: application/json' \\
  -d '{"target": "192.168.1.0/24", "profile": "quick", "authorized": true}'

\# Poll it
curl http\://localhost:8000/api/scans/\<scan-id>

\# Export when it completes
curl -O -J http\://localhost:8000/api/scans/\<scan-id>/export/csv
\`\`\`

\`authorized\` is required and must be \`true\`. It records your attestation that
you are permitted to scan the target.

\## Testing

\`\`\`bash
\# Backend — 237 tests
cd backend && pytest

\# Frontend — 52 tests
cd frontend && npm test

\# Lint and types
cd frontend && npm run lint && npm run typecheck
\`\`\`

Backend coverage includes target validation (injection payloads, policy
limits, allowlists), argument construction (including a test that no reachable
option combination can produce a forbidden flag), XML parsing (malformed input,
XXE, partial results), subprocess handling (timeouts, cancellation, capture),
the full scan pipeline, every API endpoint, and all four report formats.

\## Security

Security notes, the threat model, and how to report a vulnerability are in
[SECURITY.md]\(SECURITY.md). In brief:

\- \*\*No shell, ever.\*\* nmap is spawned with \`create\_subprocess\_exec\` and an
  argument list. Command strings are never assembled.
\- \*\*Closed-set arguments.\*\* No endpoint accepts free-form nmap flags. Custom
  scans are built from typed enums, and a denylist rejects forbidden flags as a
  second layer.
\- \*\*Validated targets.\*\* Input must parse as an IP, CIDR or hostname and pass
  policy checks before reaching the scanner.
\- \*\*Bounded execution.\*\* Wall-clock timeout with process termination, per-host
  timeout, concurrency limit, and rate limiting on scan creation.
\- \*\*Safe XML parsing\*\* via defusedxml.
\- \*\*No secrets, no auth, no network exposure by default.\*\* Compose binds both
  ports to \`127.0.0.1\`.

\> [!WARNING]
\> NetScope has \*\*no authentication\*\*. It is designed for \`localhost\`. Do not
\> expose it to a network you do not fully trust — anyone who can reach it can
\> launch scans from your machine.

\## Contributing

Contributions are welcome. See [CONTRIBUTING.md]\(CONTRIBUTING.md) for
development setup, project layout and conventions.

Pull requests that add exploitation, credential-attack or detection-evasion
functionality will be declined — that boundary is what keeps this project
something people can safely learn from.

\## Releases

Current release: \*\*v0.1.0-beta.1\*\*. See [CHANGELOG.md]\(CHANGELOG.md) for what
is in it and the known limitations.

NetScope is pre-1.0, so minor versions may contain breaking changes. Migrations
are provided, but back up the Docker volume before upgrading if your scan
history matters.

\## Roadmap

See [ROADMAP.md]\(ROADMAP.md). Nothing there is required for the tool to be
useful today.

\## License

[MIT]\(LICENSE).

\## Disclaimer

NetScope is provided for authorized security testing and education. You are
responsible for ensuring you have permission to scan any system you target. The
authors accept no liability for misuse or for any damage arising from use of
this software.

NetScope reports what nmap observed. It does not test for vulnerabilities and
makes no claim that any service it lists is exploitable.