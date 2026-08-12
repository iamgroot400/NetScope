"""Pydantic request/response models.

These are the contract published through OpenAPI and consumed by the frontend's
generated types, so field names and optionality here are load-bearing.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import HostState, ScanProfile, ScanStatus
from app.scanner.profiles import CustomScanOptions

ORM = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------
# Scans
# --------------------------------------------------------------------------


class ScanCreate(BaseModel):
    """Request body for POST /api/scans."""

    model_config = ConfigDict(extra="forbid")

    target: Annotated[str, Field(min_length=1, max_length=255)] = Field(
        description="IPv4/IPv6 address, CIDR range, or hostname.",
        examples=["10.0.0.5", "192.168.1.0/24", "scanme.nmap.org"],
    )
    profile: ScanProfile = Field(
        default=ScanProfile.QUICK, description="Which scan profile to run."
    )
    options: CustomScanOptions | None = Field(
        default=None,
        description="Required when profile is 'custom'; ignored for other profiles.",
    )
    #: The UI requires this checkbox before enabling submit. Recording it makes
    #: the authorization attestation part of the audit trail, not just UI text.
    authorized: bool = Field(
        description=(
            "Attestation that you own the target or have explicit written "
            "permission to scan it."
        )
    )

    @field_validator("authorized")
    @classmethod
    def _require_authorization(cls, value: bool) -> bool:
        if not value:
            raise ValueError("You must confirm you are authorized to scan this target.")
        return value


class ServiceRead(BaseModel):
    model_config = ORM

    name: str | None = None
    product: str | None = None
    version: str | None = None
    extra_info: str | None = None
    tunnel: str | None = None
    confidence: int | None = None
    cpe: str | None = None


class PortRead(BaseModel):
    model_config = ORM

    id: str
    number: int
    protocol: str
    state: str
    reason: str | None = None
    service: ServiceRead | None = None


class HostSummary(BaseModel):
    model_config = ORM

    id: str
    ip_address: str
    hostname: str | None = None
    state: HostState
    os_name: str | None = None
    open_port_count: int = 0


class HostRead(BaseModel):
    model_config = ORM

    id: str
    scan_id: str
    ip_address: str
    ip_version: int
    hostname: str | None = None
    state: HostState
    state_reason: str | None = None
    mac_address: str | None = None
    mac_vendor: str | None = None
    os_name: str | None = None
    os_family: str | None = None
    os_accuracy: int | None = None
    latency_seconds: float | None = None
    observed_at: datetime | None = None
    ports: list[PortRead] = Field(default_factory=list)


class ScanSummary(BaseModel):
    """Row shape for the scan history table."""

    model_config = ORM

    id: str
    target: str
    profile: ScanProfile
    status: ScanStatus
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_seconds: float | None = None
    hosts_total: int
    hosts_up: int
    open_ports_total: int
    error_message: str | None = None


class ScanRead(ScanSummary):
    """Full scan detail including every host."""

    normalized_target: str
    custom_options: dict | None = None
    command: str | None = None
    nmap_version: str | None = None
    stderr_excerpt: str | None = None
    hosts: list[HostRead] = Field(default_factory=list)


class ScanListResponse(BaseModel):
    items: list[ScanSummary]
    total: int
    limit: int
    offset: int


# --------------------------------------------------------------------------
# Scan comparison
# --------------------------------------------------------------------------


class PortChange(BaseModel):
    """One port's state across two scans. ``absent`` means the scan never saw it."""

    ip_address: str
    number: int
    protocol: str
    before_state: str
    after_state: str
    before_service: str | None = None
    after_service: str | None = None
    before_version: str | None = None
    after_version: str | None = None


class ScanComparison(BaseModel):
    baseline: ScanSummary
    current: ScanSummary
    hosts_added: list[str] = Field(default_factory=list)
    hosts_removed: list[str] = Field(default_factory=list)
    hosts_unchanged: list[str] = Field(default_factory=list)
    ports_opened: list[PortChange] = Field(default_factory=list)
    ports_closed: list[PortChange] = Field(default_factory=list)
    services_changed: list[PortChange] = Field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return bool(
            self.hosts_added
            or self.hosts_removed
            or self.ports_opened
            or self.ports_closed
            or self.services_changed
        )


# --------------------------------------------------------------------------
# Hosts, services, notes
# --------------------------------------------------------------------------


class HostPortDetail(BaseModel):
    """A port observation annotated with the scan it came from."""

    number: int
    protocol: str
    state: str
    service_name: str | None = None
    product: str | None = None
    version: str | None = None
    extra_info: str | None = None
    scan_id: str
    observed_at: datetime | None = None


class HostAggregate(BaseModel):
    """Everything known about one IP address across all scans."""

    ip_address: str
    hostname: str | None = None
    state: HostState
    mac_address: str | None = None
    mac_vendor: str | None = None
    os_name: str | None = None
    os_family: str | None = None
    os_accuracy: int | None = None
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    scan_count: int = 0
    open_port_count: int = 0
    ports: list[HostPortDetail] = Field(default_factory=list)
    scans: list[ScanSummary] = Field(default_factory=list)


class HostListItem(BaseModel):
    ip_address: str
    hostname: str | None = None
    os_name: str | None = None
    state: HostState
    open_port_count: int = 0
    scan_count: int = 0
    last_seen: datetime | None = None


class HostListResponse(BaseModel):
    items: list[HostListItem]
    total: int
    limit: int
    offset: int


class ServiceAggregate(BaseModel):
    name: str
    count: int
    host_count: int
    ports: list[int] = Field(default_factory=list)
    products: list[str] = Field(default_factory=list)


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: Annotated[str, Field(min_length=1, max_length=5000)]


class NoteRead(BaseModel):
    model_config = ORM

    id: str
    ip_address: str
    body: str
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------------------------------
# Statistics
# --------------------------------------------------------------------------


class CountItem(BaseModel):
    label: str
    count: int


class PortCountItem(BaseModel):
    port: int
    protocol: str
    service: str | None = None
    count: int


class RiskIndicator(BaseModel):
    """A flagged observation, e.g. a cleartext protocol exposed on a host.

    Risk indicators are derived purely from what the scan observed. NetScope
    does no vulnerability testing and asserts nothing about exploitability.
    """

    severity: Literal["info", "low", "medium", "high"]
    title: str
    description: str
    count: int
    hosts: list[str] = Field(default_factory=list)


class Statistics(BaseModel):
    total_scans: int
    completed_scans: int
    running_scans: int
    failed_scans: int
    unique_hosts: int
    hosts_up: int
    open_ports: int
    unique_services: int
    os_guesses: int
    average_scan_duration: float | None = None
    last_scan_at: datetime | None = None
    top_ports: list[PortCountItem] = Field(default_factory=list)
    top_services: list[CountItem] = Field(default_factory=list)
    os_distribution: list[CountItem] = Field(default_factory=list)
    port_state_distribution: list[CountItem] = Field(default_factory=list)
    hosts_by_open_ports: list[CountItem] = Field(default_factory=list)
    recent_scans: list[ScanSummary] = Field(default_factory=list)
    risk_indicators: list[RiskIndicator] = Field(default_factory=list)


# --------------------------------------------------------------------------
# Visualization
# --------------------------------------------------------------------------


class GraphNode(BaseModel):
    id: str
    label: str
    type: Literal["network", "host", "port"]
    #: Set on host nodes.
    ip_address: str | None = None
    hostname: str | None = None
    os_name: str | None = None
    state: str | None = None
    open_port_count: int | None = None
    #: Set on port nodes.
    port: int | None = None
    protocol: str | None = None
    service: str | None = None
    product: str | None = None
    version: str | None = None


class GraphEdge(BaseModel):
    source: str
    target: str


class NetworkGraph(BaseModel):
    scan_id: str | None = None
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


# --------------------------------------------------------------------------
# Meta
# --------------------------------------------------------------------------


class ProfileInfo(BaseModel):
    key: ScanProfile
    label: str
    description: str
    estimated_duration: str
    arguments: list[str] = Field(default_factory=list)


class ScannerStatus(BaseModel):
    nmap_available: bool
    nmap_version: str | None = None
    nmap_path: str | None = None
    privileged_scans_enabled: bool
    max_concurrent_scans: int
    active_scans: int
    scan_timeout_seconds: int
    max_cidr_hosts: int
    allowed_target_networks: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    database: bool
    nmap_available: bool


class ErrorResponse(BaseModel):
    detail: str
    code: str | None = None
