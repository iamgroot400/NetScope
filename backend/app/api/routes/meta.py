"""Health, scanner status and profile metadata."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.config import settings
from app.core.rate_limit import rate_limit
from app.database import get_db
from app.scanner import runner
from app.scanner.orchestrator import scan_manager
from app.scanner.profiles import PROFILE_SPECS, list_profiles
from app.schemas import HealthResponse, ProfileInfo, ScannerStatus

router = APIRouter(tags=["meta"])


@router.get("/health", response_model=HealthResponse, summary="Liveness and dependency check")
def health(db: Session = Depends(get_db)) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        database_ok = True
    except Exception:
        database_ok = False

    nmap_available = runner.is_available()
    return HealthResponse(
        status="ok" if database_ok and nmap_available else "degraded",
        version=__version__,
        database=database_ok,
        nmap_available=nmap_available,
    )


@router.get(
    "/scanner/status",
    response_model=ScannerStatus,
    dependencies=[Depends(rate_limit)],
    summary="Scanner capability and policy",
)
async def scanner_status() -> ScannerStatus:
    """Report what this instance can do and the limits it enforces.

    The UI uses this to disable scan submission with an accurate explanation
    when nmap is missing, rather than failing at submit time.
    """
    return ScannerStatus(
        nmap_available=runner.is_available(),
        nmap_version=await runner.get_version(),
        nmap_path=settings.nmap_executable,
        privileged_scans_enabled=settings.enable_privileged_scans,
        max_concurrent_scans=settings.max_concurrent_scans,
        active_scans=scan_manager.active_count,
        scan_timeout_seconds=settings.scan_timeout_seconds,
        max_cidr_hosts=settings.max_cidr_hosts,
        allowed_target_networks=settings.allowed_target_networks,
    )


@router.get(
    "/profiles",
    response_model=list[ProfileInfo],
    dependencies=[Depends(rate_limit)],
    summary="Available scan profiles",
)
def profiles() -> list[ProfileInfo]:
    return [
        ProfileInfo(
            key=spec.key,
            label=spec.label,
            description=spec.description,
            estimated_duration=spec.estimated_duration,
            arguments=list(PROFILE_SPECS[spec.key].arguments),
        )
        for spec in list_profiles()
    ]
