# Architecture

How NetScope is put together and why. If you are changing the scanner pipeline,
read this first.

## Shape of the system

Two containers and a file:

```mermaid
flowchart TB
    subgraph host["Your machine"]
        direction TB
        B["Browser<br/>localhost:3000"]

        subgraph fe["frontend container"]
            RSC["Server Components<br/>(data fetching)"]
            PROXY["/api/backend/* proxy"]
        end

        subgraph be["backend container"]
            API["FastAPI routes"]
            REPO["Repositories"]
            SCAN["Scanner pipeline"]
            NMAP["nmap"]
        end

        DB[("SQLite volume")]
    end

    B --> RSC
    B --> PROXY
    RSC --> API
    PROXY --> API
    API --> REPO --> DB
    API --> SCAN --> NMAP
    SCAN --> DB
```

The browser talks only to the Next.js origin. Two paths reach the API:

- **Server Components** (`lib/api.ts`) fetch during render, server-side. Page
  loads need no client-side data layer.
- **The proxy** (`app/api/backend/[...path]/route.ts`) forwards browser
  requests — mutations, polling, downloads.

The upstream address (`NETSCOPE_API_URL`) is server-side only and is never
`NEXT_PUBLIC_`, so the backend address never enters a client bundle. This is
why there is no CORS configuration to maintain, and why the same code works
whether the API is a Docker service or a local uvicorn process.

## Backend layers

```
api/routes/     HTTP concerns only: parse, validate, delegate, shape response
repositories/   Every database query
scanner/        Validation → argument building → execution → parsing → persistence
reports/        Rendering the same ReportData into four formats
models.py       SQLAlchemy tables
schemas.py      Pydantic request/response contracts (the published API)
config.py       All settings, from the environment
```

Route handlers stay thin. If a handler is building a query, it belongs in a
repository.

## The scanner pipeline

Five modules, one direction, no cycles:

```mermaid
flowchart LR
    T["targets.py<br/>validate"] --> P["profiles.py<br/>build argv"]
    P --> R["runner.py<br/>execute"]
    R --> PA["parser.py<br/>parse XML"]
    PA --> O["orchestrator.py<br/>persist"]
```

### `targets.py` — the boundary

The single gate between user input and the argv. Two layers:

1. **Structural** — must parse as an IPv4/IPv6 address, CIDR network, or
   RFC 1123 hostname. There is no path where an arbitrary string becomes an
   argument.
2. **Policy** — CIDR size cap, optional network allowlist, and refusal of
   address space that is never a legitimate target (multicast, broadcast,
   reserved, unspecified).

The shell-metacharacter denylist is *defence in depth*, not the primary
control. The primary control is that there is no shell.

Two decisions worth knowing:

- **Hostnames are refused when an allowlist is configured.** Checking a
  hostname against the allowlist would require resolving it, and resolution is
  influenced by whoever controls DNS. Refusing beats guessing.
- **A name whose final label is all digits is rejected as a malformed IP.**
  `999.999.999.999` is a syntactically valid DNS name but obviously a typo, and
  RFC 1123 §2.1 requires an alphabetic top-level label.

### `profiles.py` — argument construction

Arguments are *built*, never parsed from user text. Every flag nmap receives
originates from a literal in this file. The custom profile exposes typed enums
(`PortSelection`, `TimingTemplate`, `ScanTechnique`) plus booleans and a
validated port specification — never a free-text argument field.

`FORBIDDEN_ARGUMENTS` is a final assertion that no evasion or attack flag can
appear in a built argv. `test_no_forbidden_flag_is_reachable` iterates every
reachable option combination, privileged and unprivileged, and asserts none
produces one.

When `NETSCOPE_ENABLE_PRIVILEGED_SCANS` is false, requested SYN/UDP/OS options
are **downgraded rather than rejected** — the container runs unprivileged, and
producing a scan nmap would refuse is worse than quietly producing a working
connect scan and saying so in the UI.

### `runner.py` — execution

```python
process = await asyncio.create_subprocess_exec(
    *command,                      # argv list — no shell
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE,
    stdin=asyncio.subprocess.DEVNULL,
)
```

`create_subprocess_exec` with an argument list. No `shell=True`, no
`create_subprocess_shell`, no string concatenation. Shell metacharacters have
no interpreter to reach.

Every run is bounded by a wall-clock timeout. On expiry the process is
terminated, then killed if it ignores SIGTERM. Output is size-capped.

### `parser.py` — XML, not text

NetScope always runs `-oX -` and parses the structured document. Terminal
output changes between releases and drops information (CPEs, reasons,
confidence values).

Parsing uses `defusedxml`. Note that it raises its own exception hierarchy
(`DefusedXmlException`) rather than `ParseError` — both are caught and
converted to `NmapParseError`, so a hostile document fails the scan cleanly
instead of crashing the worker.

### `orchestrator.py` — lifecycle

Scans run as asyncio tasks behind a semaphore, so a burst of requests cannot
spawn unbounded nmap processes. Database writes happen via `asyncio.to_thread`
so the synchronous SQLAlchemy session never blocks the event loop.

Every terminal state is recorded: `completed`, `failed`, `timeout`,
`cancelled`. A failed scan stores nmap's stderr, because that usually says
exactly what went wrong.

## Data model

`Scan → Host → Port → Service`, with `Note` off to the side.

The one non-obvious choice: **`Note` attaches to an IP address, not a `Host`
row.** A `Host` is a point-in-time observation belonging to one scan. A note
like "revisit the HTTP service" is about the machine and must survive every
rescan, so it keys on the address that `/hosts/<ip>` is built around.

Similarly, `/api/hosts` aggregates `Host` rows by address across all scans —
the API's notion of a "host" is the logical machine, while the table stores
observations.

### Timestamps

All datetime columns use a `UTCDateTime` type decorator that normalises to
timezone-aware UTC on the way in and out. SQLite has no native timestamp type
and returns naive datetimes even for `DateTime(timezone=True)`, which caused
two real bugs: arithmetic against `datetime.now(UTC)` raised `TypeError`, and
the API serialised timestamps with no offset, which browsers render in local
time. The decorator fixes both and behaves identically on PostgreSQL.

## Frontend

Next.js App Router. Pages are Server Components that fetch through `lib/api.ts`
and pass plain data to client components for interaction.

- `lib/api.ts` — server-only (guarded by `import "server-only"`).
- `lib/client.ts` — browser, via the proxy.
- `types/api.ts` — hand-written mirror of `schemas.py`. Deliberately not
  generated, so the frontend has no build-time dependency on a running backend.
  Change one, change the other.

Polling is used for in-flight scans (2s while `queued`/`running`, stopping on a
terminal state). WebSockets would be a heavier mechanism for a page that is
typically open for under a minute.

### Design system

Tokens live in `src/app/globals.css` under `@theme`. Rules the components
follow rather than reinventing:

- Radius is small (6px controls, 8px panels).
- Elevation comes from borders; shadows are reserved for genuinely floating
  layers (dialog, popover, tooltip).
- Network data — IPs, ports, protocols, versions, commands — is set in mono
  with tabular figures via the `.data` class. Prose stays in the UI sans.
- Colour carries meaning (port/host state), not decoration.
- Motion communicates state only. Nothing loops for effect.

Fonts are the platform stack: no webfont fetch, so builds work offline and the
running app makes no third-party requests.

## Why SQLite

One file, no server, no setup — which is the whole point of a tool you clone
and run. The models and migrations are backend-agnostic, so
`NETSCOPE_DATABASE_URL` is the only change needed for PostgreSQL.

SQLite is configured with `foreign_keys=ON` (without it the `ON DELETE CASCADE`
from scan to host to port is silently ignored), WAL journaling, and a busy
timeout, since the scan worker writes while HTTP handlers read.

## Trade-offs

| Decision | Why | Cost |
|---|---|---|
| Polling over WebSockets | Simpler, no connection state, adequate for scans measured in seconds | A request every 2s while a scan runs |
| Hand-written API types | No build-time coupling to a running backend | Must be kept in sync by hand |
| In-memory rate limiting | Right fit for a single local instance | Would need Redis for multiple replicas |
| SVG graph, no library | Hierarchical data needs no force simulation; deterministic layout aids comparison | Layout code is ours to maintain |
| Unprivileged by default | Container runs as non-root; works everywhere | No SYN/UDP/OS detection without opting in |
| Bar lists instead of a chart library | Exact values and ordering matter more than shape here | No interactive charting |
