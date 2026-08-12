"""End-to-end scan pipeline: execute → parse → persist.

nmap itself is stubbed at the runner boundary (real subprocess handling is
covered in test_runner.py); everything downstream is the production code path.
"""

from __future__ import annotations

import asyncio

import pytest
from sqlalchemy.orm import Session

from app.models import Host, Port, Scan, ScanProfile, ScanStatus, Service
from app.scanner import orchestrator
from app.scanner.orchestrator import ScanManager
from app.scanner.runner import NmapResult
from app.scanner.targets import validate_target


def _result(stdout: str = "", *, stderr: str = "", timed_out: bool = False, code: int = 0):
    return NmapResult(
        returncode=code,
        stdout=stdout,
        stderr=stderr,
        duration_seconds=1.5,
        timed_out=timed_out,
        command=["nmap", "-oX", "-", "10.0.0.0/29"],
    )


@pytest.fixture
def queued_scan(db: Session) -> Scan:
    scan = Scan(
        target="10.0.0.0/29",
        normalized_target="10.0.0.0/29",
        profile=ScanProfile.SERVICE,
        status=ScanStatus.QUEUED,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


@pytest.fixture
def stub_nmap(monkeypatch: pytest.MonkeyPatch):
    """Replace the nmap invocation with a canned result."""

    def _install(result: NmapResult):
        async def fake_run(_arguments, timeout_seconds=None):
            return result

        monkeypatch.setattr(orchestrator.runner, "run_nmap", fake_run)
        monkeypatch.setattr(orchestrator.runner, "resolve_executable", lambda: "/usr/bin/nmap")

    return _install


async def _run_to_completion(scan_id: str) -> None:
    manager = ScanManager()
    manager.submit(scan_id, validate_target("10.0.0.0/29"), ScanProfile.SERVICE, None)
    # Drain the task the manager created.
    await asyncio.gather(*list(manager._tasks.values()), return_exceptions=True)


@pytest.mark.asyncio
class TestSuccessfulScan:
    async def test_persists_hosts_ports_and_services(
        self, db: Session, queued_scan: Scan, sample_xml: str, stub_nmap
    ) -> None:
        stub_nmap(_result(sample_xml))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        scan = db.get(Scan, queued_scan.id)
        assert scan.status is ScanStatus.COMPLETED
        assert scan.hosts_up == 2
        assert scan.hosts_total == 8
        assert scan.open_ports_total == 4
        assert scan.nmap_version == "7.94"
        assert scan.error_message is None

        assert db.query(Host).filter(Host.scan_id == scan.id).count() == 3
        assert db.query(Port).count() == 5
        assert db.query(Service).count() == 5

    async def test_records_timing_and_command(
        self, db: Session, queued_scan: Scan, sample_xml: str, stub_nmap
    ) -> None:
        stub_nmap(_result(sample_xml))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        scan = db.get(Scan, queued_scan.id)
        assert scan.started_at is not None
        assert scan.finished_at is not None
        assert scan.duration_seconds == pytest.approx(34.72)
        assert "nmap" in scan.command

    async def test_service_details_survive_the_round_trip(
        self, db: Session, queued_scan: Scan, sample_xml: str, stub_nmap
    ) -> None:
        stub_nmap(_result(sample_xml))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        ssh = (
            db.query(Service)
            .join(Port, Port.id == Service.port_id)
            .filter(Port.number == 22)
            .one()
        )
        assert ssh.name == "ssh"
        assert ssh.product == "OpenSSH"
        assert ssh.version == "8.9p1 Ubuntu 3ubuntu0.4"
        assert "openssh" in ssh.cpe


@pytest.mark.asyncio
class TestFailureHandling:
    async def test_timeout_is_recorded_not_swallowed(
        self, db: Session, queued_scan: Scan, stub_nmap
    ) -> None:
        stub_nmap(_result(timed_out=True))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        scan = db.get(Scan, queued_scan.id)
        assert scan.status is ScanStatus.TIMEOUT
        assert "timeout" in scan.error_message.lower()
        assert db.query(Host).count() == 0

    async def test_unparseable_output_surfaces_nmap_stderr(
        self, db: Session, queued_scan: Scan, stub_nmap
    ) -> None:
        stub_nmap(_result("", stderr='Failed to resolve "nosuchhost".', code=1))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        scan = db.get(Scan, queued_scan.id)
        assert scan.status is ScanStatus.FAILED
        assert "Failed to resolve" in scan.error_message
        assert "Failed to resolve" in scan.stderr_excerpt

    async def test_garbage_output_fails_the_scan_cleanly(
        self, db: Session, queued_scan: Scan, stub_nmap
    ) -> None:
        stub_nmap(_result("this is not xml"))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        scan = db.get(Scan, queued_scan.id)
        assert scan.status is ScanStatus.FAILED
        assert scan.finished_at is not None

    async def test_xxe_payload_fails_the_scan_without_crashing_the_worker(
        self, db: Session, queued_scan: Scan, stub_nmap
    ) -> None:
        xxe = (
            '<?xml version="1.0"?>'
            '<!DOCTYPE nmaprun [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
            "<nmaprun version='7.94'><host><address addr='&x;' addrtype='ipv4'/></host></nmaprun>"
        )
        stub_nmap(_result(xxe))
        await _run_to_completion(queued_scan.id)

        db.expire_all()
        scan = db.get(Scan, queued_scan.id)
        assert scan.status is ScanStatus.FAILED
        assert db.query(Host).count() == 0


@pytest.mark.asyncio
class TestConcurrencyControl:
    async def test_manager_reports_active_scans(
        self, db: Session, queued_scan: Scan, sample_xml: str, stub_nmap
    ) -> None:
        stub_nmap(_result(sample_xml))
        manager = ScanManager()
        assert manager.active_count == 0

        manager.submit(queued_scan.id, validate_target("10.0.0.5"), ScanProfile.QUICK, None)
        assert manager.active_count == 1

        await asyncio.gather(*manager._tasks.values(), return_exceptions=True)
        assert manager.active_count == 0

    async def test_cancel_marks_the_scan_cancelled(
        self, db: Session, queued_scan: Scan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        async def slow_run(_arguments, timeout_seconds=None):
            await asyncio.sleep(30)
            return _result()

        monkeypatch.setattr(orchestrator.runner, "run_nmap", slow_run)
        monkeypatch.setattr(orchestrator.runner, "resolve_executable", lambda: "/usr/bin/nmap")

        manager = ScanManager()
        manager.submit(queued_scan.id, validate_target("10.0.0.5"), ScanProfile.QUICK, None)
        await asyncio.sleep(0.1)

        assert await manager.cancel(queued_scan.id) is True

        db.expire_all()
        assert db.get(Scan, queued_scan.id).status is ScanStatus.CANCELLED

    async def test_cancelling_an_unknown_scan_is_a_no_op(self) -> None:
        assert await ScanManager().cancel("does-not-exist") is False
