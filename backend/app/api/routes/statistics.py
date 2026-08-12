"""Dashboard statistics."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.database import get_db
from app.repositories import statistics as stats_repo
from app.schemas import Statistics

router = APIRouter(tags=["statistics"])


@router.get(
    "/statistics",
    response_model=Statistics,
    dependencies=[Depends(rate_limit)],
    summary="Aggregate statistics for the dashboard",
)
def get_statistics(db: Session = Depends(get_db)) -> Statistics:
    return stats_repo.build_statistics(db)
