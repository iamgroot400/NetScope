"""Dashboard aggregates and observation-based risk indicators."""

from __future__ import annotations

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Host, HostState, Port, Scan, ScanStatus, Service
from app.schemas import CountItem, PortCountItem, RiskIndicator, ScanSummary, Statistics

RECENT_SCAN_LIMIT = 5
TOP_N = 8

#: Services that carry credentials or data without transport encryption.
CLEARTEXT_SERVICES = {"telnet", "ftp", "http", "pop3", "imap", "smtp", "rlogin", "rsh", "vnc"}
#: Services that should essentially never face an untrusted network.
SENSITIVE_MANAGEMENT_SERVICES = {
    "ms-wbt-server": "Remote Desktop",
    "microsoft-ds": "SMB",
    "netbios-ssn": "NetBIOS",
    "mysql": "MySQL",
    "ms-sql-s": "MSSQL",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch",
    "memcached": "Memcached",
    "docker": "Docker API",
    "rdp": "Remote Desktop",
}


def build_statistics(session: Session) -> Statistics:
    status_counts = dict(
        session.execute(select(Scan.status, func.count(Scan.id)).group_by(Scan.status)).all()
    )
    total_scans = sum(status_counts.values())

    unique_hosts = session.execute(
        select(func.count(func.distinct(Host.ip_address)))
    ).scalar_one()
    hosts_up = session.execute(
        select(func.count(func.distinct(Host.ip_address))).where(Host.state == HostState.UP)
    ).scalar_one()
    open_ports = session.execute(
        select(func.count(Port.id)).where(Port.state == "open")
    ).scalar_one()
    unique_services = session.execute(
        select(func.count(func.distinct(Service.name))).where(Service.name.is_not(None))
    ).scalar_one()
    os_guesses = session.execute(
        select(func.count(func.distinct(Host.os_name))).where(Host.os_name.is_not(None))
    ).scalar_one()

    average_duration = session.execute(
        select(func.avg(Scan.duration_seconds)).where(
            Scan.status == ScanStatus.COMPLETED, Scan.duration_seconds.is_not(None)
        )
    ).scalar_one_or_none()

    last_scan_at = session.execute(select(func.max(Scan.created_at))).scalar_one_or_none()

    recent = (
        session.execute(select(Scan).order_by(Scan.created_at.desc()).limit(RECENT_SCAN_LIMIT))
        .scalars()
        .all()
    )

    return Statistics(
        total_scans=total_scans,
        completed_scans=status_counts.get(ScanStatus.COMPLETED, 0),
        running_scans=status_counts.get(ScanStatus.RUNNING, 0)
        + status_counts.get(ScanStatus.QUEUED, 0),
        failed_scans=status_counts.get(ScanStatus.FAILED, 0)
        + status_counts.get(ScanStatus.TIMEOUT, 0),
        unique_hosts=unique_hosts,
        hosts_up=hosts_up,
        open_ports=open_ports,
        unique_services=unique_services,
        os_guesses=os_guesses,
        average_scan_duration=float(average_duration) if average_duration is not None else None,
        last_scan_at=last_scan_at,
        top_ports=_top_ports(session),
        top_services=_top_services(session),
        os_distribution=_os_distribution(session),
        port_state_distribution=_port_states(session),
        hosts_by_open_ports=_hosts_by_open_ports(session),
        recent_scans=[ScanSummary.model_validate(scan) for scan in recent],
        risk_indicators=build_risk_indicators(session),
    )


def _top_ports(session: Session) -> list[PortCountItem]:
    rows = session.execute(
        select(
            Port.number,
            Port.protocol,
            func.max(Service.name).label("service"),
            func.count(Port.id).label("count"),
        )
        .outerjoin(Service, Service.port_id == Port.id)
        .where(Port.state == "open")
        .group_by(Port.number, Port.protocol)
        .order_by(func.count(Port.id).desc(), Port.number.asc())
        .limit(TOP_N)
    ).all()
    return [
        PortCountItem(
            port=row.number, protocol=row.protocol, service=row.service, count=row.count
        )
        for row in rows
    ]


def _top_services(session: Session) -> list[CountItem]:
    rows = session.execute(
        select(Service.name, func.count(Service.id).label("count"))
        .join(Port, Port.id == Service.port_id)
        .where(Service.name.is_not(None), Port.state == "open")
        .group_by(Service.name)
        .order_by(func.count(Service.id).desc())
        .limit(TOP_N)
    ).all()
    return [CountItem(label=name, count=count) for name, count in rows]


def _os_distribution(session: Session) -> list[CountItem]:
    rows = session.execute(
        select(
            func.coalesce(Host.os_family, Host.os_name).label("label"),
            func.count(func.distinct(Host.ip_address)).label("count"),
        )
        .where(func.coalesce(Host.os_family, Host.os_name).is_not(None))
        .group_by("label")
        .order_by(func.count(func.distinct(Host.ip_address)).desc())
        .limit(TOP_N)
    ).all()
    return [CountItem(label=row.label, count=row.count) for row in rows]


def _port_states(session: Session) -> list[CountItem]:
    rows = session.execute(
        select(Port.state, func.count(Port.id))
        .group_by(Port.state)
        .order_by(func.count(Port.id).desc())
    ).all()
    return [CountItem(label=state, count=count) for state, count in rows]


def _hosts_by_open_ports(session: Session) -> list[CountItem]:
    """Bucket hosts by how much surface they expose."""
    per_host = (
        select(
            Host.ip_address,
            func.count(case((Port.state == "open", Port.id))).label("open_ports"),
        )
        .outerjoin(Port, Port.host_id == Host.id)
        .group_by(Host.ip_address)
        .subquery()
    )

    buckets = [
        ("None", 0, 0),
        ("1–2", 1, 2),
        ("3–5", 3, 5),
        ("6–10", 6, 10),
        ("11+", 11, 10**6),
    ]
    items: list[CountItem] = []
    for label, low, high in buckets:
        count = session.execute(
            select(func.count())
            .select_from(per_host)
            .where(per_host.c.open_ports >= low, per_host.c.open_ports <= high)
        ).scalar_one()
        if count:
            items.append(CountItem(label=label, count=count))
    return items


def build_risk_indicators(session: Session, scan_id: str | None = None) -> list[RiskIndicator]:
    """Derive risk indicators from observed ports and services.

    These are *observations*, not vulnerability findings: NetScope never probes
    for exploitability. Each indicator says "this was seen exposed", which is
    the kind of signal that is useful when reviewing an attack surface.
    """
    statement = (
        select(Host.ip_address, Port.number, Port.protocol, Service.name)
        .join(Port, Port.host_id == Host.id)
        .outerjoin(Service, Service.port_id == Port.id)
        .where(Port.state == "open")
    )
    if scan_id:
        statement = statement.where(Host.scan_id == scan_id)

    rows = session.execute(statement).all()
    if not rows:
        return []

    cleartext: dict[str, set[str]] = {}
    management: dict[str, set[str]] = {}
    wide_surface: dict[str, int] = {}

    for ip_address, number, _protocol, service_name in rows:
        wide_surface[ip_address] = wide_surface.get(ip_address, 0) + 1
        name = (service_name or "").lower()

        if name in CLEARTEXT_SERVICES and number not in (443, 8443):
            cleartext.setdefault(name, set()).add(ip_address)
        if name in SENSITIVE_MANAGEMENT_SERVICES:
            management.setdefault(name, set()).add(ip_address)

    indicators: list[RiskIndicator] = []

    for name, ips in sorted(cleartext.items(), key=lambda item: -len(item[1])):
        indicators.append(
            RiskIndicator(
                severity="medium" if name in {"telnet", "ftp"} else "low",
                title=f"Cleartext service exposed: {name}",
                description=(
                    f"{name.upper()} transmits data without transport encryption. "
                    f"Observed on {len(ips)} host(s)."
                ),
                count=len(ips),
                hosts=sorted(ips),
            )
        )

    for name, ips in sorted(management.items(), key=lambda item: -len(item[1])):
        label = SENSITIVE_MANAGEMENT_SERVICES[name]
        indicators.append(
            RiskIndicator(
                severity="high"
                if name in {"redis", "memcached", "mongodb", "docker"}
                else "medium",
                title=f"{label} reachable on the scanned network",
                description=(
                    f"{label} is exposed on {len(ips)} host(s). Confirm this is "
                    "intentional and that access is restricted."
                ),
                count=len(ips),
                hosts=sorted(ips),
            )
        )

    broad = {ip: count for ip, count in wide_surface.items() if count >= 10}
    if broad:
        indicators.append(
            RiskIndicator(
                severity="low",
                title="Hosts with a large exposed surface",
                description=(
                    f"{len(broad)} host(s) expose 10 or more open ports. Review "
                    "whether every listening service is required."
                ),
                count=len(broad),
                hosts=sorted(broad),
            )
        )

    severity_order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    indicators.sort(key=lambda item: (severity_order[item.severity], -item.count))
    return indicators
