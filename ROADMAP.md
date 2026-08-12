# Roadmap

NetScope is useful today. Nothing on this list is required for that — these are
directions the project could grow, roughly in the order they would add value.

Priorities are shaped by what makes the tool better at its one job:
understanding a network you are authorized to scan. Anything that would turn it
into an exploitation framework is permanently out of scope.

## Near term

**Scheduled scans.**
Re-run a saved target on an interval and keep the history, so drift on your own
network is visible without remembering to look. Needs a scheduler, a job table,
and careful thought about not surprising anyone with unattended scanning.

**Asset tagging.**
Free-form tags on an address (`production`, `lab`, `iot`, `investigate`) with
filtering across hosts and scans. A natural extension of notes.

**Richer scan comparison.**
The current diff covers hosts and ports. Extend it to a timeline view for a
single address, and let a comparison be exported as a report.

**Screenshots in the README.**
Deliberately absent until they can be captured from a real populated instance
rather than mocked up.

## Medium term

**PostgreSQL support.**
The models and migrations are already backend-agnostic — `NETSCOPE_DATABASE_URL`
is the only change needed. What is missing is testing the migrations against
Postgres in CI and documenting the switch.

**Authentication.**
Only worth doing alongside multi-user support. Single-user localhost is the
current design, and adding a login screen without a reason to have one would
be theatre.

**Multi-user workspaces.**
Separate scan histories per user, with an owner on every scan. A significant
change to the data model; only worth it if people actually want to share an
instance.

**More export formats.**
Markdown for engagement notes, and possibly a structured format other tools
consume.

**IPv6 improvements.**
IPv6 targets work today. Range handling and the map layout could both be better
for v6-heavy networks.

## Longer term / speculative

**Vulnerability intelligence integration.**
Map observed CPEs to known CVEs from a public feed. This is the item requiring
the most care: NetScope must keep saying "this version is *associated with*
these advisories", never "this host is vulnerable". Correlation is not
verification, and the UI has to make that distinction impossible to misread.

**Topology inference.**
Use traceroute data to draw actual network structure rather than the flat
network → host → port tree.

**Plugin-style parsers.**
Import results from other tools that emit structured output, so NetScope
becomes a general recon workspace rather than an nmap-only one.

**Playwright end-to-end tests.**
Unit and component coverage is solid on both sides. Full browser E2E needs a
running stack in CI, which is a meaningful amount of setup for the additional
confidence it buys.

## Not planned

To be explicit, so nobody spends time on a PR that will be declined:

- Exploitation, payloads, or post-exploitation tooling
- Credential attacks, brute forcing, or password spraying
- Detection evasion — decoys, source spoofing, fragmentation, paranoid timing
- Denial-of-service functionality
- Scanning-as-a-service, or any hosted version that receives your scan data
- Telemetry or analytics of any kind

## Contributing to the roadmap

Open an issue to discuss an item before starting significant work on it —
especially anything touching the scanner pipeline. See
[CONTRIBUTING.md](CONTRIBUTING.md).
