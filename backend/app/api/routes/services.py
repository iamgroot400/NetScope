"""Service inventory across scans."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.database import get_db
from app.repositories import hosts as host_repo
from app.schemas import ServiceAggregate

router = APIRouter(prefix="/services", tags=["services"])


@router.get(
    "",
    response_model=list[ServiceAggregate],
    dependencies=[Depends(rate_limit)],
    summary="Aggregate detected services",
)
def list_services(
    db: Session = Depends(get_db),
    scan_id: str | None = Query(None, max_length=32, description="Limit to a single scan."),
    limit: int = Query(100, ge=1, le=500),
) -> list[ServiceAggregate]:
    return host_repo.list_services(db, scan_id=scan_id, limit=limit)
