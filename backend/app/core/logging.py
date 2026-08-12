"""Logging configuration."""

from __future__ import annotations

import logging
import sys

from app.config import settings

LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def configure_logging() -> None:
    level = logging.DEBUG if settings.debug else logging.INFO
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # SQLAlchemy's INFO level echoes every statement; keep it at WARNING.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
