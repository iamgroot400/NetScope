"""Parser for nmap's XML output.

NetScope always runs nmap with ``-oX -`` and parses the structured document
rather than scraping human-readable terminal output, which changes between
releases and drops information (CPEs, reasons, confidence values).

Parsing uses ``defusedxml`` so that even though the input originates from a
local trusted process, entity-expansion and external-entity classes of attack
are structurally unavailable.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from xml.etree.ElementTree import Element

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError, fromstring

logger = logging.getLogger(__name__)


class NmapParseError(ValueError):
    """The output could not be parsed as an nmap XML document."""


@dataclass(slots=True)
class ParsedService:
    name: str | None = None
    product: str | None = None
    version: str | None = None
    extra_info: str | None = None
    tunnel: str | None = None
    confidence: int | None = None
    cpe: str | None = None

    @property
    def is_empty(self) -> bool:
        return not any((self.name, self.product, self.version, self.extra_info, self.cpe))


@dataclass(slots=True)
class ParsedPort:
    number: int
    protocol: str
    state: str
    reason: str | None = None
    service: ParsedService | None = None


@dataclass(slots=True)
class ParsedHost:
    ip_address: str
    ip_version: int = 4
    hostname: str | None = None
    state: str = "unknown"
    state_reason: str | None = None
    mac_address: str | None = None
    mac_vendor: str | None = None
    os_name: str | None = None
    os_family: str | None = None
    os_accuracy: int | None = None
    latency_seconds: float | None = None
    observed_at: datetime | None = None
    ports: list[ParsedPort] = field(default_factory=list)

    @property
    def open_port_count(self) -> int:
        return sum(1 for port in self.ports if port.state == "open")


@dataclass(slots=True)
class ParsedScan:
    nmap_version: str | None = None
    command: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    elapsed_seconds: float | None = None
    exit_status: str | None = None
    #: runstats summary line, e.g. "Nmap done at …; 1 IP address (1 host up)…"
    summary: str | None = None
    hosts_total: int = 0
    hosts_up: int = 0
    hosts: list[ParsedHost] = field(default_factory=list)

    @property
    def open_ports_total(self) -> int:
        return sum(host.open_port_count for host in self.hosts)


def _text(value: str | None) -> str | None:
    """Normalize an XML attribute: strip it, and treat empty as absent."""
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _to_int(value: str | None) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _to_float(value: str | None) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _epoch_to_datetime(value: str | None) -> datetime | None:
    seconds = _to_float(value)
    if seconds is None or seconds <= 0:
        return None
    return datetime.fromtimestamp(seconds, tz=UTC)


def _parse_service(port_element: Element) -> ParsedService | None:
    element = port_element.find("service")
    if element is None:
        return None

    cpes = [cpe.text.strip() for cpe in element.findall("cpe") if cpe.text and cpe.text.strip()]

    service = ParsedService(
        name=_text(element.get("name")),
        product=_text(element.get("product")),
        version=_text(element.get("version")),
        extra_info=_text(element.get("extrainfo")),
        tunnel=_text(element.get("tunnel")),
        confidence=_to_int(element.get("conf")),
        cpe=", ".join(cpes) or None,
    )
    return None if service.is_empty else service


def _parse_ports(host_element: Element) -> list[ParsedPort]:
    ports_element = host_element.find("ports")
    if ports_element is None:
        return []

    ports: list[ParsedPort] = []
    for port_element in ports_element.findall("port"):
        number = _to_int(port_element.get("portid"))
        if number is None:
            continue

        state_element = port_element.find("state")
        ports.append(
            ParsedPort(
                number=number,
                protocol=_text(port_element.get("protocol")) or "tcp",
                state=(_text(state_element.get("state")) if state_element is not None else None)
                or "unknown",
                reason=(
                    _text(state_element.get("reason")) if state_element is not None else None
                ),
                service=_parse_service(port_element),
            )
        )

    ports.sort(key=lambda port: (port.protocol, port.number))
    return ports


def _parse_addresses(host_element: Element, host: ParsedHost) -> None:
    for address in host_element.findall("address"):
        addr = _text(address.get("addr"))
        addr_type = _text(address.get("addrtype"))
        if not addr:
            continue
        if addr_type == "ipv4":
            host.ip_address = addr
            host.ip_version = 4
        elif addr_type == "ipv6":
            host.ip_address = addr
            host.ip_version = 6
        elif addr_type == "mac":
            host.mac_address = addr
            host.mac_vendor = _text(address.get("vendor"))


def _parse_os(host_element: Element, host: ParsedHost) -> None:
    os_element = host_element.find("os")
    if os_element is None:
        return

    # nmap emits osmatch elements pre-sorted by accuracy; take the best one.
    matches = os_element.findall("osmatch")
    if not matches:
        return

    best = max(matches, key=lambda match: _to_int(match.get("accuracy")) or 0)
    host.os_name = _text(best.get("name"))
    host.os_accuracy = _to_int(best.get("accuracy"))

    os_class = best.find("osclass")
    if os_class is not None:
        host.os_family = _text(os_class.get("osfamily"))


def _parse_host(host_element: Element) -> ParsedHost | None:
    host = ParsedHost(ip_address="")
    _parse_addresses(host_element, host)
    if not host.ip_address:
        logger.debug("Skipping <host> element without an IP address")
        return None

    status = host_element.find("status")
    if status is not None:
        host.state = _text(status.get("state")) or "unknown"
        host.state_reason = _text(status.get("reason"))

    hostnames = host_element.find("hostnames")
    if hostnames is not None:
        names = hostnames.findall("hostname")
        if names:
            # Prefer the PTR record; fall back to whatever nmap listed first.
            ptr = next((name for name in names if name.get("type") == "PTR"), names[0])
            host.hostname = _text(ptr.get("name"))

    times = host_element.find("times")
    if times is not None:
        # srtt is a smoothed round-trip time in microseconds.
        srtt = _to_float(times.get("srtt"))
        if srtt is not None:
            host.latency_seconds = srtt / 1_000_000

    host.observed_at = _epoch_to_datetime(host_element.get("endtime")) or _epoch_to_datetime(
        host_element.get("starttime")
    )

    _parse_os(host_element, host)
    host.ports = _parse_ports(host_element)
    return host


def parse_scan_xml(xml_output: str) -> ParsedScan:
    """Parse an nmap XML document into structured results.

    Args:
        xml_output: Raw contents of ``nmap -oX -`` stdout.

    Returns:
        A :class:`ParsedScan` with every host, port and service found.

    Raises:
        NmapParseError: The document is empty, malformed, or not nmap XML.
    """
    if not xml_output or not xml_output.strip():
        raise NmapParseError("nmap produced no XML output.")

    try:
        root = fromstring(xml_output)
    except ParseError as exc:
        raise NmapParseError(f"Malformed nmap XML output: {exc}") from exc
    except DefusedXmlException as exc:
        # Entity/DTD/external-reference abuse. defusedxml raises its own
        # hierarchy rather than ParseError, so it needs handling here or the
        # scan worker sees an unexpected exception instead of a failed scan.
        raise NmapParseError(f"Refused to parse unsafe XML construct: {exc}") from exc

    if root.tag != "nmaprun":
        raise NmapParseError(f"Expected an <nmaprun> document, found <{root.tag}>.")

    scan = ParsedScan(
        nmap_version=_text(root.get("version")),
        command=_text(root.get("args")),
        started_at=_epoch_to_datetime(root.get("start")),
    )

    for host_element in root.findall("host"):
        parsed = _parse_host(host_element)
        if parsed is not None:
            scan.hosts.append(parsed)

    runstats = root.find("runstats")
    if runstats is not None:
        finished = runstats.find("finished")
        if finished is not None:
            scan.finished_at = _epoch_to_datetime(finished.get("time"))
            scan.elapsed_seconds = _to_float(finished.get("elapsed"))
            scan.exit_status = _text(finished.get("exit"))
            scan.summary = _text(finished.get("summary"))

        hosts_stats = runstats.find("hosts")
        if hosts_stats is not None:
            scan.hosts_total = _to_int(hosts_stats.get("total")) or 0
            scan.hosts_up = _to_int(hosts_stats.get("up")) or 0

    # Fall back to counting when runstats is absent (interrupted scans).
    if not scan.hosts_total:
        scan.hosts_total = len(scan.hosts)
    if not scan.hosts_up:
        scan.hosts_up = sum(1 for host in scan.hosts if host.state == "up")

    scan.hosts.sort(key=_host_sort_key)
    return scan


def _host_sort_key(host: ParsedHost) -> tuple:
    """Sort hosts numerically by address so 10.0.0.9 precedes 10.0.0.10."""
    try:
        import ipaddress

        return (0, int(ipaddress.ip_address(host.ip_address)))
    except ValueError:  # pragma: no cover - defensive
        return (1, host.ip_address)
