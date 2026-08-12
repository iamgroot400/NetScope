"""Scan comparison: what changed between two scans of the same estate."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Host, Port, Scan, ScanProfile, ScanStatus, Service


def _make_scan(db: Session, layout: dict[str, list[tuple[int, str, str]]]) -> Scan:
    """Build a completed scan from {ip: [(port, state, service), ...]}."""
    scan = Scan(
        target="10.0.0.0/29",
        normalized_target="10.0.0.0/29",
        profile=ScanProfile.SERVICE,
        status=ScanStatus.COMPLETED,
    )
    db.add(scan)
    for ip_address, ports in layout.items():
        host = Host(scan=scan, ip_address=ip_address, state="up")
        db.add(host)
        for number, state, service_name in ports:
            port = Port(host=host, number=number, protocol="tcp", state=state)
            db.add(port)
            db.add(Service(port=port, name=service_name))
    db.commit()
    db.refresh(scan)
    return scan


@pytest.fixture
def baseline(db: Session) -> Scan:
    return _make_scan(
        db,
        {
            "10.0.0.5": [(22, "open", "ssh"), (80, "open", "http")],
            "10.0.0.6": [(3389, "open", "ms-wbt-server")],
        },
    )


@pytest.fixture
def current(db: Session) -> Scan:
    return _make_scan(
        db,
        {
            "10.0.0.5": [(22, "open", "ssh"), (80, "closed", "http"), (443, "open", "https")],
            "10.0.0.7": [(21, "open", "ftp")],
        },
    )


class TestComparison:
    def test_detects_added_and_removed_hosts(
        self, client: TestClient, baseline: Scan, current: Scan
    ) -> None:
        body = client.get(f"/api/scans/{baseline.id}/compare/{current.id}").json()
        assert body["hosts_added"] == ["10.0.0.7"]
        assert body["hosts_removed"] == ["10.0.0.6"]
        assert body["hosts_unchanged"] == ["10.0.0.5"]

    def test_detects_newly_opened_ports(
        self, client: TestClient, baseline: Scan, current: Scan
    ) -> None:
        body = client.get(f"/api/scans/{baseline.id}/compare/{current.id}").json()
        opened = {(item["ip_address"], item["number"]) for item in body["ports_opened"]}
        assert ("10.0.0.5", 443) in opened
        assert ("10.0.0.7", 21) in opened

    def test_detects_closed_ports(
        self, client: TestClient, baseline: Scan, current: Scan
    ) -> None:
        body = client.get(f"/api/scans/{baseline.id}/compare/{current.id}").json()
        closed = {(item["ip_address"], item["number"]) for item in body["ports_closed"]}
        assert ("10.0.0.5", 80) in closed
        assert ("10.0.0.6", 3389) in closed

    def test_unchanged_port_is_not_reported(
        self, client: TestClient, baseline: Scan, current: Scan
    ) -> None:
        body = client.get(f"/api/scans/{baseline.id}/compare/{current.id}").json()
        for bucket in ("ports_opened", "ports_closed", "services_changed"):
            assert not any(
                item["ip_address"] == "10.0.0.5" and item["number"] == 22
                for item in body[bucket]
            )

    def test_absent_ports_are_labelled(
        self, client: TestClient, baseline: Scan, current: Scan
    ) -> None:
        body = client.get(f"/api/scans/{baseline.id}/compare/{current.id}").json()
        new_port = next(item for item in body["ports_opened"] if item["number"] == 443)
        assert new_port["before_state"] == "absent"
        assert new_port["after_state"] == "open"

    def test_detects_a_changed_service_version(self, client: TestClient, db: Session) -> None:
        old = _make_scan(db, {"10.0.0.5": [(80, "open", "http")]})
        new = _make_scan(db, {"10.0.0.5": [(80, "open", "nginx")]})
        body = client.get(f"/api/scans/{old.id}/compare/{new.id}").json()
        changed = body["services_changed"]
        assert len(changed) == 1
        assert changed[0]["before_service"] == "http"
        assert changed[0]["after_service"] == "nginx"

    def test_comparing_a_scan_to_itself_shows_no_changes(
        self, client: TestClient, baseline: Scan
    ) -> None:
        body = client.get(f"/api/scans/{baseline.id}/compare/{baseline.id}").json()
        assert body["hosts_added"] == []
        assert body["hosts_removed"] == []
        assert body["ports_opened"] == []
        assert body["ports_closed"] == []
        assert body["services_changed"] == []

    def test_unknown_scan_returns_404(self, client: TestClient, baseline: Scan) -> None:
        assert client.get(f"/api/scans/{baseline.id}/compare/nope").status_code == 404
        assert client.get(f"/api/scans/nope/compare/{baseline.id}").status_code == 404
