"""Scan queries."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Host, Port, Scan, ScanProfile, ScanStatus


def create(
    session: Session,
    *,
    target: str,
    normalized_target: str,
    profile: ScanProfile,
    custom_options: dict | None,
) -> Scan:
    scan = Scan(
        target=target,
        normalized_target=normalized_target,
        profile=profile,
        custom_options=custom_options,
        status=ScanStatus.QUEUED,
    )
    session.add(scan)
    session.commit()
    session.refresh(scan)
    return scan


def get(session: Session, scan_id: str) -> Scan | None:
    """Load a scan without its hosts (list/status views)."""
    return session.get(Scan, scan_id)


def get_with_hosts(session: Session, scan_id: str) -> Scan | None:
    """Load a scan and eagerly fetch hosts → ports → services.

    Eager loading matters here: a /24 result is hundreds of ports, and lazy
    loading would issue a query per port.
    """
    statement = (
        select(Scan)
        .where(Scan.id == scan_id)
        .options(selectinload(Scan.hosts).selectinload(Host.ports).selectinload(Port.service))
    )
    return session.execute(statement).scalar_one_or_none()


def list_scans(
    session: Session,
    *,
    limit: int = 25,
    offset: int = 0,
    status: ScanStatus | None = None,
    profile: ScanProfile | None = None,
    search: str | None = None,
) -> tuple[list[Scan], int]:
    """Return a page of scans (newest first) plus the unfiltered-by-page total."""
    filters = []
    if status is not None:
        filters.append(Scan.status == status)
    if profile is not None:
        filters.append(Scan.profile == profile)
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Scan.target.ilike(pattern), Scan.id.ilike(pattern)))

    base = select(Scan)
    if filters:
        base = base.where(*filters)

    total = session.execute(select(func.count()).select_from(base.subquery())).scalar_one()

    rows = (
        session.execute(base.order_by(Scan.created_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )
    return list(rows), total


def delete(session: Session, scan: Scan) -> None:
    """Delete a scan; hosts, ports and services cascade."""
    session.delete(scan)
    session.commit()


def count_by_status(session: Session) -> dict[ScanStatus, int]:
    rows = session.execute(select(Scan.status, func.count(Scan.id)).group_by(Scan.status)).all()
    return dict(rows)
