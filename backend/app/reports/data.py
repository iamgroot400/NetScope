"""Shared report model.

Every export format renders the same :class:`ReportData`, so a PDF and a CSV of
the same scan can never disagree.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

from app.models import Scan


@dataclass(slots=True)
class ReportPort:
    number: int
    protocol: str
    state: str
    service: str
    product: str
    version: str
    extra_info: str

    @property
    def version_display(self) -> str:
        return " ".join(part for part in (self.product, self.version) if part)


@dataclass(slots=True)
class ReportHost:
    ip_address: str
    hostname: str
    state: str
    mac_address: str
    mac_vendor: str
    os_name: str
    os_accuracy: int | None
    latency_seconds: float | None
    ports: list[ReportPort] = field(default_factory=list)

    @property
    def open_ports(self) -> list[ReportPort]:
        return [port for port in self.ports if port.state == "open"]


@dataclass(slots=True)
class ReportData:
    scan_id: str
    target: str
    normalized_target: str
    profile: str
    status: str
    command: str
    nmap_version: str
    created_at: datetime | None
    started_at: datetime | None
    finished_at: datetime | None
    duration_seconds: float | None
    hosts_total: int
    hosts_up: int
    open_ports_total: int
    error_message: str
    generated_at: datetime
    hosts: list[ReportHost] = field(default_factory=list)

    @property
    def hosts_with_open_ports(self) -> list[ReportHost]:
        return [host for host in self.hosts if host.open_ports]

    @property
    def service_counts(self) -> list[tuple[str, int]]:
        counter: Counter[str] = Counter()
        for host in self.hosts:
            for port in host.open_ports:
                counter[port.service or "unknown"] += 1
        return counter.most_common()

    @property
    def port_counts(self) -> list[tuple[int, int]]:
        counter: Counter[int] = Counter()
        for host in self.hosts:
            for port in host.open_ports:
                counter[port.number] += 1
        return counter.most_common(10)

    @property
    def duration_display(self) -> str:
        if self.duration_seconds is None:
            return "—"
        if self.duration_seconds < 60:
            return f"{self.duration_seconds:.2f}s"
        minutes, seconds = divmod(int(self.duration_seconds), 60)
        return f"{minutes}m {seconds}s"

    @property
    def filename_stem(self) -> str:
        safe_target = "".join(
            char if char.isalnum() or char in "-._" else "-" for char in self.target
        )
        return f"netscope-{safe_target}-{self.scan_id[:8]}"


def _clean(value: object) -> str:
    return str(value) if value not in (None, "") else ""


def build_report_data(scan: Scan, generated_at: datetime) -> ReportData:
    """Project a Scan (with hosts eagerly loaded) into the report model."""
    hosts: list[ReportHost] = []
    for host in scan.hosts:
        ports = [
            ReportPort(
                number=port.number,
                protocol=port.protocol,
                state=port.state,
                service=_clean(port.service.name if port.service else None),
                product=_clean(port.service.product if port.service else None),
                version=_clean(port.service.version if port.service else None),
                extra_info=_clean(port.service.extra_info if port.service else None),
            )
            for port in sorted(scan_ports(host), key=lambda item: (item.protocol, item.number))
        ]
        hosts.append(
            ReportHost(
                ip_address=host.ip_address,
                hostname=_clean(host.hostname),
                state=host.state.value,
                mac_address=_clean(host.mac_address),
                mac_vendor=_clean(host.mac_vendor),
                os_name=_clean(host.os_name),
                os_accuracy=host.os_accuracy,
                latency_seconds=host.latency_seconds,
                ports=ports,
            )
        )

    return ReportData(
        scan_id=scan.id,
        target=scan.target,
        normalized_target=scan.normalized_target,
        profile=scan.profile.value,
        status=scan.status.value,
        command=_clean(scan.command),
        nmap_version=_clean(scan.nmap_version),
        created_at=scan.created_at,
        started_at=scan.started_at,
        finished_at=scan.finished_at,
        duration_seconds=scan.duration_seconds,
        hosts_total=scan.hosts_total,
        hosts_up=scan.hosts_up,
        open_ports_total=scan.open_ports_total,
        error_message=_clean(scan.error_message),
        generated_at=generated_at,
        hosts=sorted(hosts, key=lambda host: host.ip_address),
    )


def scan_ports(host) -> list:
    """Indirection so tests can feed lightweight stand-ins for Host."""
    return list(host.ports)
