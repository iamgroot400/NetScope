"""Host and service queries.

A "host" in the API sense is an *IP address* aggregated across every scan that
observed it, which is what the /hosts/<ip> page shows. The Host table stores
per-scan observations, so these helpers roll them up.
"""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Host, HostState, Port, Scan, Service
from app.schemas import (
    HostAggregate,
    HostListItem,
    HostPortDetail,
    ScanSummary,
    ServiceAggregate,
)


def _open_port_count_subquery():
    """Count of open ports per host row."""
    return (
        select(Port.host_id, func.count(Port.id).label("open_ports"))
        .where(Port.state == "open")
        .group_by(Port.host_id)
        .subquery()
    )


def list_hosts(
    session: Session,
    *,
    limit: int = 50,
    offset: int = 0,
    search: str | None = None,
    state: HostState | None = None,
    scan_id: str | None = None,
) -> tuple[list[HostListItem], int]:
    """List distinct IP addresses with their most recent observation."""
    open_ports = _open_port_count_subquery()

    # Latest observation per IP wins for hostname/OS/state display.
    latest = (
        select(
            Host.ip_address,
            func.max(Host.observed_at).label("last_seen"),
        )
        .group_by(Host.ip_address)
        .subquery()
    )

    statement = (
        select(
            Host.ip_address,
            func.max(Host.hostname).label("hostname"),
            func.max(Host.os_name).label("os_name"),
            func.max(Host.state).label("state"),
            func.coalesce(func.max(open_ports.c.open_ports), 0).label("open_port_count"),
            func.count(func.distinct(Host.scan_id)).label("scan_count"),
            latest.c.last_seen,
        )
        .join(latest, latest.c.ip_address == Host.ip_address)
        .outerjoin(open_ports, open_ports.c.host_id == Host.id)
        .group_by(Host.ip_address, latest.c.last_seen)
    )

    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Host.ip_address.ilike(pattern), Host.hostname.ilike(pattern)))
    if state is not None:
        filters.append(Host.state == state)
    if scan_id:
        filters.append(Host.scan_id == scan_id)
    if filters:
        statement = statement.where(*filters)

    total = session.execute(select(func.count()).select_from(statement.subquery())).scalar_one()

    rows = session.execute(
        statement.order_by(latest.c.last_seen.desc().nullslast()).limit(limit).offset(offset)
    ).all()

    items = [
        HostListItem(
            ip_address=row.ip_address,
            hostname=row.hostname,
            os_name=row.os_name,
            state=_coerce_state(row.state),
            open_port_count=row.open_port_count or 0,
            scan_count=row.scan_count or 0,
            last_seen=row.last_seen,
        )
        for row in rows
    ]
    return items, total


def get_host_aggregate(session: Session, ip_address: str) -> HostAggregate | None:
    """Build the full cross-scan picture of one IP address."""
    observations = (
        session.execute(
            select(Host)
            .where(Host.ip_address == ip_address)
            .options(selectinload(Host.ports).selectinload(Port.service))
            .order_by(Host.observed_at.desc().nullslast())
        )
        .scalars()
        .all()
    )
    if not observations:
        return None

    latest = observations[0]

    scan_ids = [observation.scan_id for observation in observations]
    scan_rows = (
        session.execute(
            select(Scan).where(Scan.id.in_(scan_ids)).order_by(Scan.created_at.desc())
        )
        .scalars()
        .all()
    )

    # Deduplicate ports by (number, protocol), keeping the newest observation
    # so a port that has since closed does not mask the current state.
    seen: dict[tuple[int, str], HostPortDetail] = {}
    for observation in observations:
        for port in observation.ports:
            key = (port.number, port.protocol)
            if key in seen:
                continue
            service = port.service
            seen[key] = HostPortDetail(
                number=port.number,
                protocol=port.protocol,
                state=port.state,
                service_name=service.name if service else None,
                product=service.product if service else None,
                version=service.version if service else None,
                extra_info=service.extra_info if service else None,
                scan_id=observation.scan_id,
                observed_at=observation.observed_at,
            )

    ports = sorted(seen.values(), key=lambda item: (item.protocol, item.number))
    observed_times = [obs.observed_at for obs in observations if obs.observed_at]

    return HostAggregate(
        ip_address=ip_address,
        hostname=_first_not_none(obs.hostname for obs in observations),
        state=latest.state,
        mac_address=_first_not_none(obs.mac_address for obs in observations),
        mac_vendor=_first_not_none(obs.mac_vendor for obs in observations),
        os_name=_first_not_none(obs.os_name for obs in observations),
        os_family=_first_not_none(obs.os_family for obs in observations),
        os_accuracy=_first_not_none(obs.os_accuracy for obs in observations),
        first_seen=min(observed_times) if observed_times else None,
        last_seen=max(observed_times) if observed_times else None,
        scan_count=len({obs.scan_id for obs in observations}),
        open_port_count=sum(1 for port in ports if port.state == "open"),
        ports=ports,
        scans=[ScanSummary.model_validate(scan) for scan in scan_rows],
    )


def list_services(
    session: Session, *, scan_id: str | None = None, limit: int = 100
) -> list[ServiceAggregate]:
    """Aggregate observed services by name."""
    statement = (
        select(
            Service.name,
            func.count(Service.id).label("count"),
            func.count(func.distinct(Host.ip_address)).label("host_count"),
        )
        .join(Port, Port.id == Service.port_id)
        .join(Host, Host.id == Port.host_id)
        .where(Service.name.is_not(None), Port.state == "open")
        .group_by(Service.name)
        .order_by(func.count(Service.id).desc())
        .limit(limit)
    )
    if scan_id:
        statement = statement.where(Host.scan_id == scan_id)

    aggregates: list[ServiceAggregate] = []
    for name, count, host_count in session.execute(statement).all():
        detail = select(Port.number, Service.product).join(Service, Service.port_id == Port.id)
        detail = detail.join(Host, Host.id == Port.host_id).where(
            Service.name == name, Port.state == "open"
        )
        if scan_id:
            detail = detail.where(Host.scan_id == scan_id)

        rows = session.execute(detail).all()
        aggregates.append(
            ServiceAggregate(
                name=name,
                count=count,
                host_count=host_count,
                ports=sorted({row.number for row in rows}),
                products=sorted({row.product for row in rows if row.product}),
            )
        )
    return aggregates


def _coerce_state(value: object) -> HostState:
    if isinstance(value, HostState):
        return value
    try:
        return HostState(str(value))
    except ValueError:
        return HostState.UNKNOWN


def _first_not_none(values):
    for value in values:
        if value:
            return value
    return None
