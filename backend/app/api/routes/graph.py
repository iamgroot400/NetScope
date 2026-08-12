"""Network graph for the visualization page."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.database import get_db
from app.repositories import graph as graph_repo
from app.repositories import scans as scan_repo
from app.schemas import NetworkGraph

router = APIRouter(tags=["visualization"])


@router.get(
    "/graph",
    response_model=NetworkGraph,
    dependencies=[Depends(rate_limit)],
    summary="Network → host → port graph",
)
def get_graph(
    db: Session = Depends(get_db),
    scan_id: str | None = Query(
        None, max_length=32, description="Graph one scan; omit for the most recent scan."
    ),
) -> NetworkGraph:
    if scan_id and scan_repo.get(db, scan_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Scan {scan_id} not found.")
    return graph_repo.build_graph(db, scan_id)
