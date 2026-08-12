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
> **Only scan systems you own or have explicit permission to test.**
>
> Port scanning without authorization may be illegal. NetScope is intended for
> your own machines and networks, authorized security testing, lab environments,
> and CTF/training targets where scanning is permitted.

---

## What is NetScope?

`nmap -sV 192.168.1.10` gives you a wall of text.

NetScope turns those results into a searchable and visual interface where you
can:

- Search and filter scan results
- View discovered hosts
- Inspect ports and services
- Track scan history
- Compare scans
- Visualize networks
- Add notes to hosts
- Export reports

NetScope is a **GUI and analysis layer around Nmap**.

Nmap performs the actual scanning. NetScope handles the results.

```text
Target
  │
  ▼
Nmap
  │
  ▼
XML
  │
  ▼
Parser
  │
  ▼
SQLite
  │
  ├── Hosts
  ├── Ports
  ├── Services
  ├── History
  ├── Comparisons
  └── Reports