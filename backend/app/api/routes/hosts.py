"""Host listing, host detail and per-host notes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.database import get_db
from app.models import HostState
from app.repositories import hosts as host_repo
from app.repositories import notes as note_repo
from app.scanner.targets import TargetValidationError, validate_target
from app.schemas import (
    ErrorResponse,
    HostAggregate,
    HostListResponse,
    NoteCreate,
    NoteRead,
)

router = APIRouter(prefix="/hosts", tags=["hosts"])


def _validate_ip_path_param(ip_address: str) -> str:
    """Path params are user input too — validate before querying."""
    try:
        target = validate_target(ip_address)
    except TargetValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if target.is_network:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Expected a single address, not a range."
        )
    return target.normalized


@router.get(
    "",
    response_model=HostListResponse,
    dependencies=[Depends(rate_limit)],
    summary="List discovered hosts",
)
def list_hosts(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=255),
    state: HostState | None = Query(None),
    scan_id: str | None = Query(None, max_length=32),
) -> HostListResponse:
    items, total = host_repo.list_hosts(
        db, limit=limit, offset=offset, search=search, state=state, scan_id=scan_id
    )
    return HostListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/{ip_address}",
    response_model=HostAggregate,
    dependencies=[Depends(rate_limit)],
    responses={404: {"model": ErrorResponse}},
    summary="Everything known about one address",
)
def get_host(ip_address: str, db: Session = Depends(get_db)) -> HostAggregate:
    normalized = _validate_ip_path_param(ip_address)
    aggregate = host_repo.get_host_aggregate(db, normalized)
    if aggregate is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=f"No scan has observed {normalized}.",
        )
    return aggregate


# --------------------------------------------------------------------------
# Notes
# --------------------------------------------------------------------------


@router.get(
    "/{ip_address}/notes",
    response_model=list[NoteRead],
    dependencies=[Depends(rate_limit)],
    summary="List notes for a host",
)
def list_notes(ip_address: str, db: Session = Depends(get_db)) -> list[NoteRead]:
    normalized = _validate_ip_path_param(ip_address)
    return [NoteRead.model_validate(note) for note in note_repo.list_for_host(db, normalized)]


@router.post(
    "/{ip_address}/notes",
    response_model=NoteRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit)],
    summary="Add a note to a host",
)
def create_note(
    ip_address: str, payload: NoteCreate, db: Session = Depends(get_db)
) -> NoteRead:
    normalized = _validate_ip_path_param(ip_address)
    note = note_repo.create(db, normalized, payload.body)
    return NoteRead.model_validate(note)


@router.put(
    "/{ip_address}/notes/{note_id}",
    response_model=NoteRead,
    dependencies=[Depends(rate_limit)],
    summary="Update a note",
)
def update_note(
    ip_address: str, note_id: str, payload: NoteCreate, db: Session = Depends(get_db)
) -> NoteRead:
    normalized = _validate_ip_path_param(ip_address)
    note = note_repo.get(db, note_id)
    if note is None or note.ip_address != normalized:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Note not found.")
    return NoteRead.model_validate(note_repo.update(db, note, payload.body))


@router.delete(
    "/{ip_address}/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limit)],
    summary="Delete a note",
)
def delete_note(ip_address: str, note_id: str, db: Session = Depends(get_db)) -> Response:
    normalized = _validate_ip_path_param(ip_address)
    note = note_repo.get(db, note_id)
    if note is None or note.ip_address != normalized:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Note not found.")
    note_repo.delete(db, note)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
