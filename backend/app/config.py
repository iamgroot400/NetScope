"""Application configuration, sourced entirely from the environment.

Every tunable that affects scanning behaviour (timeouts, concurrency, target
allowlists, privilege level) lives here so an operator can lock the deployment
down without touching code.
"""

from __future__ import annotations

import shutil
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="NETSCOPE_",
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- Application -----------------------------------------------------
    app_name: str = "NetScope API"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api"

    # ---- Database --------------------------------------------------------
    # SQLite by default. Swapping this for a `postgresql+psycopg://…` URL is
    # the only change required to move to PostgreSQL — no model changes.
    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'data' / 'netscope.db').as_posix()}"

    # ---- CORS ------------------------------------------------------------
    # NoDecode: pydantic-settings would otherwise try to JSON-parse these before
    # the validator below runs, so a plain "a,b" env value would fail outright.
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    # ---- Nmap ------------------------------------------------------------
    nmap_path: str = "nmap"
    #: Hard ceiling on a single scan. The subprocess is killed when it elapses.
    scan_timeout_seconds: int = Field(default=900, ge=10, le=86_400)
    #: Passed to nmap as --host-timeout so one dead host cannot stall a sweep.
    host_timeout_seconds: int = Field(default=300, ge=10, le=86_400)
    #: Number of scans permitted to run concurrently on this instance.
    max_concurrent_scans: int = Field(default=2, ge=1, le=16)
    #: Privileged scan types (-sS, -sU, -O) require root/CAP_NET_RAW. When
    #: false, the argument builder silently downgrades to unprivileged
    #: equivalents rather than emitting a scan that nmap will reject.
    enable_privileged_scans: bool = False

    # ---- Target policy ---------------------------------------------------
    #: Largest CIDR expansion accepted, in host addresses. /22 = 1024.
    max_cidr_hosts: int = Field(default=1024, ge=1, le=65_536)
    #: When non-empty, every target must fall inside one of these networks.
    #: Set this in shared or lab deployments, e.g. "10.10.10.0/24,10.129.0.0/16".
    allowed_target_networks: Annotated[list[str], NoDecode] = Field(default_factory=list)
    #: Allow targets that resolve outside RFC1918/loopback space. Disable to
    #: restrict an instance to lab networks only.
    allow_public_targets: bool = True

    # ---- Rate limiting ---------------------------------------------------
    rate_limit_enabled: bool = True
    #: Requests per window for general read endpoints.
    rate_limit_requests: int = Field(default=120, ge=1)
    rate_limit_window_seconds: int = Field(default=60, ge=1)
    #: Scan creation is far more expensive, so it gets its own tighter budget.
    scan_rate_limit_requests: int = Field(default=10, ge=1)
    scan_rate_limit_window_seconds: int = Field(default=300, ge=1)

    @field_validator("cors_origins", "allowed_target_networks", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        """Accept both a JSON list and a plain comma-separated env string."""
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                return value  # let pydantic parse the JSON form
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value

    @property
    def nmap_executable(self) -> str | None:
        """Absolute path to nmap, or None when it is not installed.

        Resolving once here means the runner never has to rely on PATH lookup
        semantics at exec time.
        """
        return shutil.which(self.nmap_path)

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
