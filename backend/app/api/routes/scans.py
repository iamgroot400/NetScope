"""Scan creation, retrieval, deletion and export."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit, scan_rate_limit
from app.database import get_db
from app.models import Scan, ScanProfile, ScanStatus
from app.reports import build_report_data, render_csv, render_html, render_pdf
from app.repositories import comparison as comparison_repo
from app.repositories import scans as scan_repo
from app.scanner import runner
from app.scanner.orchestrator import scan_manager
from app.scanner.profiles import ArgumentBuildError, build_arguments, describe_command
from app.scanner.targets import TargetValidationError, validate_target
from app.schemas import (
    ErrorResponse,
    ScanComparison,
    ScanCreate,
    ScanListResponse,
    ScanRead,
    ScanSummary,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/scans", tags=["scans"])


def _get_scan_or_404(db: Session, scan_id: str) -> Scan:
    scan = scan_repo.get_with_hosts(db, scan_id)
    if scan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Scan {scan_id} not found.")
    return scan


@router.post(
    "",
    response_model=ScanRead,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(scan_rate_limit)],
    responses={
        400: {"model": ErrorResponse, "description": "Invalid or disallowed target"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        503: {"model": ErrorResponse, "description": "nmap is unavailable"},
    },
    summary="Start an authorized scan",
)
async def create_scan(payload: ScanCreate, db: Session = Depends(get_db)) -> ScanRead:
    """Validate a target and queue a scan.

    Returns 202 immediately with a scan in the ``queued`` state; poll
    ``GET /api/scans/{id}`` for progress.
    """
    # Validate input before checking for nmap: a malformed or disallowed target
    # is a client error whether or not the scanner happens to be installed.
    try:
        target = validate_target(payload.target)
    except TargetValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if payload.profile is ScanProfile.CUSTOM and payload.options is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="The custom profile requires an 'options' object.",
        )

    # Build the argv now so a bad option set fails fast with a 400 rather than
    # surfacing later as a failed background scan.
    try:
        arguments = build_arguments(target, payload.profile, payload.options)
    except ArgumentBuildError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not runner.is_available():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "nmap is not installed on the server. Install nmap or run "
                "NetScope with Docker Compose, where it ships in the backend image."
            ),
        )

    scan = scan_repo.create(
        db,
        target=payload.target.strip(),
        normalized_target=target.normalized,
        profile=payload.profile,
        custom_options=payload.options.model_dump(mode="json") if payload.options else None,
    )
    scan.command = describe_command(runner.resolve_executable(), arguments)
    db.commit()
    db.refresh(scan)

    scan_manager.submit(scan.id, target, payload.profile, payload.options)
    logger.info("Queued scan %s for target %s", scan.id, target.normalized)

    return ScanRead.model_validate(scan)


@router.get(
    "",
    response_model=ScanListResponse,
    dependencies=[Depends(rate_limit)],
    summary="List scans",
)
def list_scans(
    db: Session = Depends(get_db),
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status_filter: ScanStatus | None = Query(None, alias="status"),
    profile: ScanProfile | None = Query(None),
    search: str | None = Query(None, max_length=255),
) -> ScanListResponse:
    items, total = scan_repo.list_scans(
        db,
        limit=limit,
        offset=offset,
        status=status_filter,
        profile=profile,
        search=search,
    )
    return ScanListResponse(
        items=[ScanSummary.model_validate(scan) for scan in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{scan_id}",
    response_model=ScanRead,
    dependencies=[Depends(rate_limit)],
    summary="Get a scan with full results",
)
def get_scan(scan_id: str, db: Session = Depends(get_db)) -> ScanRead:
    return ScanRead.model_validate(_get_scan_or_404(db, scan_id))


@router.delete(
    "/{scan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limit)],
    summary="Delete a scan and its results",
)
async def delete_scan(scan_id: str, db: Session = Depends(get_db)) -> Response:
    scan = scan_repo.get(db, scan_id)
    if scan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Scan {scan_id} not found.")

    # Stop the nmap process first so it cannot write rows to a deleted scan.
    await scan_manager.cancel(scan_id)
    scan_repo.delete(db, scan)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{scan_id}/cancel",
    response_model=ScanSummary,
    dependencies=[Depends(rate_limit)],
    summary="Cancel a running scan",
)
async def cancel_scan(scan_id: str, db: Session = Depends(get_db)) -> ScanSummary:
    scan = scan_repo.get(db, scan_id)
    if scan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Scan {scan_id} not found.")
    if scan.status.is_terminal:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail=f"Scan is already {scan.status.value} and cannot be cancelled.",
        )

    await scan_manager.cancel(scan_id)
    db.refresh(scan)
    return ScanSummary.model_validate(scan)


@router.get(
    "/{baseline_id}/compare/{current_id}",
    response_model=ScanComparison,
    dependencies=[Depends(rate_limit)],
    responses={404: {"model": ErrorResponse}},
    summary="Diff two scans",
)
def compare_scans(
    baseline_id: str, current_id: str, db: Session = Depends(get_db)
) -> ScanComparison:
    """Report hosts and ports that appeared, disappeared or changed service."""
    result = comparison_repo.compare(db, baseline_id, current_id)
    if result is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="One or both scans could not be found."
        )
    return result


# --------------------------------------------------------------------------
# Exports
# --------------------------------------------------------------------------


def _report_for(db: Session, scan_id: str):
    scan = _get_scan_or_404(db, scan_id)
    return build_report_data(scan, datetime.now(UTC))


@router.get(
    "/{scan_id}/export/json",
    dependencies=[Depends(rate_limit)],
    summary="Export scan results as JSON",
)
def export_json(scan_id: str, db: Session = Depends(get_db)) -> Response:
    scan = _get_scan_or_404(db, scan_id)
    payload = ScanRead.model_validate(scan).model_dump(mode="json")
    report = build_report_data(scan, datetime.now(UTC))
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": f'attachment; filename="{report.filename_stem}.json"'},
    )


@router.get(
    "/{scan_id}/export/csv",
    dependencies=[Depends(rate_limit)],
    response_class=Response,
    summary="Export scan results as CSV",
)
def export_csv(scan_id: str, db: Session = Depends(get_db)) -> Response:
    report = _report_for(db, scan_id)
    return Response(
        content=render_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{report.filename_stem}.csv"'},
    )


@router.get(
    "/{scan_id}/report",
    dependencies=[Depends(rate_limit)],
    response_class=HTMLResponse,
    summary="Render a formatted HTML report",
)
def html_report(
    scan_id: str,
    db: Session = Depends(get_db),
    download: bool = Query(False, description="Send as an attachment instead of inline."),
) -> Response:
    report = _report_for(db, scan_id)
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{report.filename_stem}.html"'
    return HTMLResponse(content=render_html(report), headers=headers)


@router.get(
    "/{scan_id}/report/pdf",
    dependencies=[Depends(rate_limit)],
    response_class=Response,
    summary="Render a formatted PDF report",
)
def pdf_report(scan_id: str, db: Session = Depends(get_db)) -> Response:
    report = _report_for(db, scan_id)
    return Response(
        content=render_pdf(report),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report.filename_stem}.pdf"'},
    )


@router.get(
    "/{scan_id}/export/nmap-xml-equivalent",
    include_in_schema=False,
)
def export_command(scan_id: str, db: Session = Depends(get_db)) -> Response:
    """Return the exact command that produced this scan, for reproducibility."""
    scan = _get_scan_or_404(db, scan_id)
    return Response(
        content=json.dumps({"command": scan.command}, indent=2),
        media_type="application/json",
    )

