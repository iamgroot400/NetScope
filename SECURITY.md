# Security Policy

## Reporting a vulnerability

Please report security issues **privately** rather than in a public issue.

Use [GitHub's private vulnerability reporting](https://github.com/iamgroot400/netscope/security/advisories/new)
on this repository. Include:

- what the issue is and where in the code it lives,
- how to reproduce it,
- what an attacker gains.

You can expect an acknowledgement within a few days. Please give a reasonable
window to ship a fix before disclosing publicly.

## Threat model

NetScope is a **local, single-user tool**. It ships with no authentication
because it is meant to be reachable only from the machine it runs on — the
Compose file binds both ports to `127.0.0.1` for exactly that reason.

> [!WARNING]
> Anyone who can reach a NetScope instance can launch nmap scans from the host
> it runs on. Do not expose it to an untrusted network, and do not put it behind
> a public reverse proxy without adding authentication yourself.

The threats the codebase actively defends against:

| Threat | Control |
|---|---|
| Command injection through a scan target | Structural validation, then `subprocess_exec` with an argv list. There is no shell anywhere in the execution path. |
| Argument injection (smuggling nmap flags) | Arguments are built from literals. Request bodies use `extra="forbid"`, targets starting with `-` are rejected, and a denylist blocks forbidden flags. |
| Abuse of the tool for attacks | No exploitation, credential or evasion functionality exists. Decoys, spoofing, fragmentation, `-T0`/`-T1` and intrusive NSE categories are rejected by the argument builder. |
| Scanning unintended networks | Optional network allowlist, CIDR size cap, and an option to refuse public targets. Multicast, broadcast and reserved space are always refused. |
| Resource exhaustion | Per-scan wall-clock timeout with process termination, per-host timeout, concurrency semaphore, output size cap, and rate limiting on scan creation. |
| XXE / entity expansion in scan output | `defusedxml` for all parsing; unsafe constructs raise rather than resolve. |
| CSV injection in exports | Values beginning with `=`, `+`, `-`, `@` or control characters are prefixed so spreadsheets treat them as text. Hostnames come from PTR records the scanned network controls. |
| XSS through scan data | Service banners are attacker-influenced. React escapes by default, and the standalone HTML report escapes explicitly. |
| Traversal through the API proxy | The upstream origin is fixed server-side; only path segments are forwarded, and `.`/`..` are rejected. |

### Known limitations

These are deliberate scope decisions, documented rather than hidden:

- **No authentication or authorization.** Single-user, localhost-only.
- **Rate limiting is per-process and in-memory.** Correct for a single
  instance; a multi-replica deployment would need a shared store.
- **The authorization checkbox is an attestation, not a control.** It records
  intent. It cannot verify you actually have permission.
- **Notes and targets are stored in plaintext** in a local SQLite file. Anyone
  with filesystem access to that file can read your scan history.

## Responsible use

Port scanning systems you do not own or have written permission to test is
illegal in many jurisdictions, regardless of intent or whether any damage
occurs. NetScope is intended for:

- machines and networks you own,
- lab environments you control,
- CTF and training platforms whose rules explicitly permit scanning,
- engagements with written authorization.

Contributions adding exploitation, credential-attack or detection-evasion
functionality will be declined.
