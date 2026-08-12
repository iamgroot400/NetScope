"""NetScope FastAPI application."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes import api_router
from app.config import settings
from app.core.logging import configure_logging
from app.database import Base, engine
from app.scanner import runner
from app.scanner.orchestrator import scan_manager

logger = logging.getLogger(__name__)

DESCRIPTION = """
**NetScope** is an educational network reconnaissance and visualization platform.

Scan targets you own or are explicitly authorized to test — CTF boxes, Hack The
Box and TryHackMe labs, and your own networks.

### Design notes

* Nmap runs through `subprocess_exec` with an argument list. There is no shell,
  and no endpoint accepts free-form command text.
* Every target passes structural validation (IP / CIDR / hostname) and policy
  validation (size limits, network allowlist) before it reaches the scanner.
* Results come from parsed nmap XML, never from scraping terminal output.
* NetScope performs reconnaissance only. It contains no exploitation
  functionality and exposes no detection-evasion options.
"""

TAGS_METADATA = [
    {"name": "scans", "description": "Create, inspect, delete and export scans."},
    {"name": "hosts", "description": "Discovered hosts and their notes."},
    {"name": "services", "description": "Aggregated service inventory."},
    {"name": "statistics", "description": "Dashboard aggregates."},
    {"name": "visualization", "description": "Graph data for the network map."},
    {"name": "meta", "description": "Health, scanner capability and scan profiles."},
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()

    # SQLite deployments create the schema on boot so `docker compose up` just
    # works. Alembic remains the source of truth for schema changes and is what
    # a PostgreSQL deployment should use.
    Base.metadata.create_all(bind=engine)

    if runner.is_available():
        version = await runner.get_version()
        logger.info("nmap %s detected at %s", version or "?", settings.nmap_executable)
    else:
        logger.warning(
            "nmap was not found on PATH. The API will serve stored results, but "
            "scan creation will return 503 until nmap is installed."
        )

    yield

    await scan_manager.shutdown()


app = FastAPI(
    title=settings.app_name,
    description=DESCRIPTION,
    version=__version__,
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={"name": "NetScope", "url": "https://github.com/iamgroot400/netscope"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Baseline hardening headers on every response."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Flatten pydantic errors into a single readable message for the UI."""
    messages = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"] if part != "body")
        message = error.get("msg", "invalid value")
        messages.append(f"{location}: {message}" if location else message)
    return JSONResponse(
        status_code=422,
        content={"detail": "; ".join(messages), "code": "validation_error"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    """Never leak a traceback to the client; log it instead."""
    logger.exception("Unhandled error", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error.", "code": "internal_error"},
    )


app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": __version__,
        "docs": "/docs",
        "openapi": "/openapi.json",
    }
