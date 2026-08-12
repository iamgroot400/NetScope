# Contributing to NetScope

Thanks for your interest. NetScope is a small, focused project, and the goal is
to keep it that way: a clear, well-tested layer over nmap that anyone can clone
and understand.

## Scope

**In scope:** better parsing, better visualization, better reports, better UX,
more export formats, performance, accessibility, packaging, documentation.

**Out of scope, permanently:** exploitation, payloads, credential attacks,
brute forcing, and detection-evasion features. Pull requests adding these will
be declined. That boundary is the reason this project can exist as something
people learn from — please do not ask for an exception.

## Getting set up

```bash
git clone https://github.com/iamgroot400/Netscope.git
cd netscope

# Backend
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

nmap must be on your PATH to run scans. Without it the app still runs and tells
you scanning is unavailable, which is enough for most frontend work.

## Repository layout

```
netscope/
├── backend/
│   ├── app/
│   │   ├── api/routes/      HTTP endpoints — thin; they call repositories
│   │   ├── core/            Logging, rate limiting
│   │   ├── reports/         JSON/CSV/HTML/PDF generation
│   │   ├── repositories/    All database queries live here
│   │   ├── scanner/         targets → profiles → runner → parser → orchestrator
│   │   ├── config.py        Every setting, sourced from the environment
│   │   ├── models.py        SQLAlchemy models
│   │   └── schemas.py       Pydantic request/response contracts
│   ├── alembic/             Migrations
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/             Next.js App Router pages
│       ├── components/      ui/ primitives + feature components
│       ├── lib/             api.ts (server), client.ts (browser), format.ts
│       └── types/api.ts     Mirrors backend/app/schemas.py
├── docs/
└── .github/workflows/
```

### Where things belong

- **Route handlers stay thin.** Validation and orchestration, then delegate.
  Database queries go in `repositories/`, never inline in a route.
- **The scanner pipeline is one-way:** `targets.py` validates → `profiles.py`
  builds argv → `runner.py` executes → `parser.py` parses →
  `orchestrator.py` persists. Keep those responsibilities separate.
- **Frontend data fetching** happens in Server Components via `lib/api.ts`.
  Browser-side calls go through `lib/client.ts`, which proxies via Next.js.
- **`types/api.ts` mirrors `schemas.py` by hand.** Change one, change the other.

## Security-critical code

Three modules gate everything that reaches the operating system. Changes there
get extra scrutiny, and every change needs tests:

| File | Invariant |
|---|---|
| `scanner/targets.py` | Nothing reaches nmap that is not a validated IP, CIDR or hostname |
| `scanner/profiles.py` | Every flag originates from a literal in this file; forbidden flags are unreachable |
| `scanner/runner.py` | No shell; argv only; always bounded by a timeout |

Rules that are not up for negotiation:

1. **Never build a command string.** Always pass an argument list.
2. **Never add a free-text field** that reaches nmap arguments.
3. **Never remove the timeout** or make it unbounded.
4. **Parse XML, do not scrape text output.**

## Style

**Python** — type hints throughout, Google-style docstrings on public
functions, `ruff` clean:

```bash
cd backend && ruff check . && ruff format --check .
```

**TypeScript** — strict mode, no `any`, ESLint clean:

```bash
cd frontend && npm run lint && npm run typecheck
```

**Comments** explain *why*, not *what*. If a line needs a comment to say what it
does, the line probably wants rewriting instead.

**UI** follows the design system in `frontend/src/app/globals.css`. Use the
existing tokens and primitives rather than introducing one-off values — new
spacing, radius or colour values should be rare and deliberate.

## Tests

Every bug fix gets a regression test; every feature gets tests for its
behaviour and its failure modes.

```bash
cd backend  && pytest
cd frontend && npm test
```

Write tests that would fail if the behaviour broke. A test asserting a
component renders without crashing is not worth the maintenance.

## Pull requests

1. Branch from `main`.
2. Keep the change focused — one concern per PR.
3. Make sure tests, lint and typecheck pass.
4. Update docs when behaviour or configuration changes.
5. Describe what changed and why. If it touches the scanner pipeline, say what
   you did to convince yourself it is still safe.

Commits: imperative mood, explain the reasoning in the body when it is not
obvious from the diff.

## Reporting bugs

Open an issue with your OS, how you are running NetScope (Docker or local),
your nmap version, what you expected, and what happened. If a scan behaved
unexpectedly, the **Command** shown on the scan detail page is the single most
useful thing to include.

For security issues, see [SECURITY.md](SECURITY.md) — please do not open a
public issue.
