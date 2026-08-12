"""ORM models: Scan → Host → Port → Service, plus per-asset Notes.

Cardinality mirrors how nmap reports results:

* one Scan has many Hosts
* one Host has many Ports
* one Port has exactly one Service (nullable when nothing was detected)

Notes are attached to an *IP address* rather than to a Host row. A Host row is
a point-in-time observation belonging to a single scan, but a note like
"revisit the HTTP service" is about the machine, so it has to outlive any one
scan and stay visible on /hosts/<ip>.
"""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, UTCDateTime


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _new_id() -> str:
    return uuid.uuid4().hex


class ScanStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in {
            ScanStatus.COMPLETED,
            ScanStatus.FAILED,
            ScanStatus.TIMEOUT,
            ScanStatus.CANCELLED,
        }


class ScanProfile(str, enum.Enum):
    QUICK = "quick"
    SERVICE = "service"
    FULL_TCP = "full_tcp"
    CUSTOM = "custom"


class HostState(str, enum.Enum):
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)

    #: Exactly what the user typed, preserved for display.
    target: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    #: Canonical form produced by the validator and handed to nmap.
    normalized_target: Mapped[str] = mapped_column(String(255), nullable=False)
    profile: Mapped[ScanProfile] = mapped_column(
        Enum(ScanProfile, native_enum=False, length=16), nullable=False
    )
    #: Validated custom-profile selections; null for the built-in profiles.
    custom_options: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    status: Mapped[ScanStatus] = mapped_column(
        Enum(ScanStatus, native_enum=False, length=16),
        nullable=False,
        default=ScanStatus.QUEUED,
        index=True,
    )
    #: The argv actually executed, shell-quoted for display only.
    command: Mapped[str | None] = mapped_column(Text, nullable=True)
    nmap_version: Mapped[str | None] = mapped_column(String(32), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=_utcnow, nullable=False, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    hosts_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hosts_up: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    open_ports_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: Trimmed nmap stderr, kept for troubleshooting failed runs.
    stderr_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)

    hosts: Mapped[list[Host]] = relationship(
        back_populates="scan", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Scan {self.id} {self.target} {self.status.value}>"


class Host(Base):
    __tablename__ = "hosts"
    __table_args__ = (Index("ix_hosts_scan_ip", "scan_id", "ip_address"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    scan_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )

    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    ip_version: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    state: Mapped[HostState] = mapped_column(
        Enum(HostState, native_enum=False, length=16), default=HostState.UNKNOWN, nullable=False
    )
    state_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)

    mac_address: Mapped[str | None] = mapped_column(String(32), nullable=True)
    mac_vendor: Mapped[str | None] = mapped_column(String(128), nullable=True)

    os_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    os_family: Mapped[str | None] = mapped_column(String(64), nullable=True)
    os_accuracy: Mapped[int | None] = mapped_column(Integer, nullable=True)

    latency_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    observed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    scan: Mapped[Scan] = relationship(back_populates="hosts")
    ports: Mapped[list[Port]] = relationship(
        back_populates="host",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Port.number",
    )

    @property
    def open_ports(self) -> list[Port]:
        return [port for port in self.ports if port.state == "open"]

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Host {self.ip_address} ({self.state.value})>"


class Port(Base):
    __tablename__ = "ports"
    __table_args__ = (
        UniqueConstraint("host_id", "number", "protocol", name="uq_port_host_number_proto"),
        Index("ix_ports_state_number", "state", "number"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    host_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("hosts.id", ondelete="CASCADE"), nullable=False, index=True
    )

    number: Mapped[int] = mapped_column(Integer, nullable=False)
    protocol: Mapped[str] = mapped_column(String(8), nullable=False, default="tcp")
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown")
    reason: Mapped[str | None] = mapped_column(String(64), nullable=True)

    host: Mapped[Host] = relationship(back_populates="ports")
    service: Mapped[Service | None] = relationship(
        back_populates="port",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Port {self.number}/{self.protocol} {self.state}>"


class Service(Base):
    """Service fingerprint for a single port (nmap's <service> element)."""

    __tablename__ = "services"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    port_id: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("ports.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    name: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    product: Mapped[str | None] = mapped_column(String(255), nullable=True)
    version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    extra_info: Mapped[str | None] = mapped_column(String(255), nullable=True)
    #: "ssl"/"tls" when nmap saw the service behind a tunnel.
    tunnel: Mapped[str | None] = mapped_column(String(32), nullable=True)
    #: How confident nmap's version detection was, 0–10.
    confidence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cpe: Mapped[str | None] = mapped_column(String(512), nullable=True)

    port: Mapped[Port] = relationship(back_populates="service")

    @property
    def display_version(self) -> str:
        return " ".join(part for part in (self.product, self.version) if part)

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Service {self.name or 'unknown'}>"


class Note(Base):
    """A free-text note pinned to an IP address across all of its scans."""

    __tablename__ = "notes"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Note {self.ip_address}>"
