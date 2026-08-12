"""Diff two scans of the same estate.

Answers the question you actually ask during recon: *what changed?* A port that
opened between Monday and Friday matters more than the raw list of open ports.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Scan
from app.repositories import scans as scan_repo
from app.schemas import PortChange, ScanComparison, ScanSummary


def _port_index(scan: Scan) -> dict[tuple[str, int, str], tuple[str, str, str]]:
    """Map (ip, port, protocol) → (state, service, version) for one scan."""
    index: dict[tuple[str, int, str], tuple[str, str, str]] = {}
    for host in scan.hosts:
        for port in host.ports:
            service = port.service
            index[(host.ip_address, port.number, port.protocol)] = (
                port.state,
                (service.name if service and service.name else ""),
                (service.display_version if service else ""),
            )
    return index


def compare(session: Session, baseline_id: str, current_id: str) -> ScanComparison | None:
    """Compare two scans. Returns None when either scan is missing."""
    baseline = scan_repo.get_with_hosts(session, baseline_id)
    current = scan_repo.get_with_hosts(session, current_id)
    if baseline is None or current is None:
        return None

    baseline_hosts = {host.ip_address for host in baseline.hosts if host.state.value == "up"}
    current_hosts = {host.ip_address for host in current.hosts if host.state.value == "up"}

    before = _port_index(baseline)
    after = _port_index(current)

    ports_opened: list[PortChange] = []
    ports_closed: list[PortChange] = []
    services_changed: list[PortChange] = []

    for key in sorted(set(before) | set(after)):
        ip_address, number, protocol = key
        old_state, old_service, old_version = before.get(key, ("absent", "", ""))
        new_state, new_service, new_version = after.get(key, ("absent", "", ""))

        was_open = old_state == "open"
        is_open = new_state == "open"

        change = PortChange(
            ip_address=ip_address,
            number=number,
            protocol=protocol,
            before_state=old_state,
            after_state=new_state,
            before_service=old_service or None,
            after_service=new_service or None,
            before_version=old_version or None,
            after_version=new_version or None,
        )

        if is_open and not was_open:
            ports_opened.append(change)
        elif was_open and not is_open:
            ports_closed.append(change)
        elif was_open and is_open and (old_service, old_version) != (new_service, new_version):
            services_changed.append(change)

    return ScanComparison(
        baseline=ScanSummary.model_validate(baseline),
        current=ScanSummary.model_validate(current),
        hosts_added=sorted(current_hosts - baseline_hosts),
        hosts_removed=sorted(baseline_hosts - current_hosts),
        hosts_unchanged=sorted(baseline_hosts & current_hosts),
        ports_opened=ports_opened,
        ports_closed=ports_closed,
        services_changed=services_changed,
    )
