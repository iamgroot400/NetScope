"""Pytest fixtures.

The database URL is set *before* any ``app.*`` import so that the cached
``Settings`` instance points at a throwaway SQLite file rather than the real
development database.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

_TEST_DB = Path(tempfile.gettempdir()) / "netscope-test.db"
os.environ["NETSCOPE_DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["NETSCOPE_RATE_LIMIT_ENABLED"] = "false"
os.environ["NETSCOPE_ALLOWED_TARGET_NETWORKS"] = ""
os.environ["NETSCOPE_ENABLE_PRIVILEGED_SCANS"] = "false"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import settings  # noqa: E402
from app.core import rate_limit as rate_limit_module  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Host, Note, Port, Scan, ScanProfile, ScanStatus, Service  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session", autouse=True)
def _create_schema() -> Iterator[None]:
    if _TEST_DB.exists():
        _TEST_DB.unlink()
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()
    _TEST_DB.unlink(missing_ok=True)


@pytest.fixture(autouse=True)
def _clean_tables() -> Iterator[None]:
    """Start every test from an empty database and a reset limiter."""
    with SessionLocal() as session:
        for model in (Service, Port, Host, Note, Scan):
            session.execute(delete(model))
        session.commit()
    rate_limit_module.general_limiter.reset()
    rate_limit_module.scan_limiter.reset()
    yield


@pytest.fixture
def db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_xml() -> str:
    return (FIXTURES / "scan_two_hosts.xml").read_text(encoding="utf-8")


@pytest.fixture
def restore_settings() -> Iterator[None]:
    """Snapshot and restore mutable policy settings around a test."""
    saved = {
        "allowed_target_networks": settings.allowed_target_networks,
        "allow_public_targets": settings.allow_public_targets,
        "max_cidr_hosts": settings.max_cidr_hosts,
        "enable_privileged_scans": settings.enable_privileged_scans,
        "rate_limit_enabled": settings.rate_limit_enabled,
    }
    yield
    for key, value in saved.items():
        setattr(settings, key, value)


@pytest.fixture
def seeded_scan(db: Session) -> Scan:
    """A completed scan with two hosts, five ports and four services."""
    scan = Scan(
        target="10.0.0.0/29",
        normalized_target="10.0.0.0/29",
        profile=ScanProfile.SERVICE,
        status=ScanStatus.COMPLETED,
        command="nmap -oX - -T4 -sV 10.0.0.0/29",
        nmap_version="7.94",
        duration_seconds=34.72,
        hosts_total=8,
        hosts_up=2,
        open_ports_total=4,
    )
    db.add(scan)

    web = Host(
        scan=scan,
        ip_address="10.0.0.5",
        hostname="web01.lab.local",
        state="up",
        os_name="Linux 4.15 - 5.8",
        os_family="Linux",
        os_accuracy=92,
        mac_address="00:0C:29:AB:CD:EF",
        mac_vendor="VMware",
    )
    windows = Host(
        scan=scan,
        ip_address="10.0.0.8",
        state="up",
        os_name="Microsoft Windows Server 2019",
        os_family="Windows",
        os_accuracy=95,
    )
    db.add_all([web, windows])

    specs = [
        (web, 22, "open", "ssh", "OpenSSH", "8.9p1"),
        (web, 80, "open", "http", "nginx", "1.18.0"),
        (web, 443, "open", "http", "nginx", "1.18.0"),
        (web, 3306, "filtered", "mysql", None, None),
        (windows, 3389, "open", "ms-wbt-server", "Microsoft Terminal Services", None),
    ]
    for host, number, state, service_name, product, version in specs:
        port = Port(host=host, number=number, protocol="tcp", state=state, reason="syn-ack")
        db.add(port)
        db.add(
            Service(
                port=port, name=service_name, product=product, version=version, confidence=10
            )
        )

    db.commit()
    db.refresh(scan)
    return scan
