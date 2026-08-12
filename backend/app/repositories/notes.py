"""Notes pinned to an IP address."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Note


def list_for_host(session: Session, ip_address: str) -> list[Note]:
    return list(
        session.execute(
            select(Note).where(Note.ip_address == ip_address).order_by(Note.created_at.desc())
        )
        .scalars()
        .all()
    )


def create(session: Session, ip_address: str, body: str) -> Note:
    note = Note(ip_address=ip_address, body=body.strip())
    session.add(note)
    session.commit()
    session.refresh(note)
    return note


def get(session: Session, note_id: str) -> Note | None:
    return session.get(Note, note_id)


def update(session: Session, note: Note, body: str) -> Note:
    note.body = body.strip()
    session.commit()
    session.refresh(note)
    return note


def delete(session: Session, note: Note) -> None:
    session.delete(note)
    session.commit()
