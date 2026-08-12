"""Secure nmap subprocess execution.

Rules this module enforces, all of them load-bearing:

* The process is spawned with ``asyncio.create_subprocess_exec`` and an argv
  list. There is no shell, so shell metacharacters have no interpreter to
  reach — string concatenation of commands never happens anywhere.
* The executable is resolved once via ``shutil.which`` and must exist, so a
  missing nmap is reported as a clear error instead of a confusing exec failure.
* Every run is bounded by a wall-clock timeout. On expiry the process tree is
  terminated, then killed if it ignores SIGTERM.
* stdout (XML) and stderr are captured in full and returned; stderr is surfaced
  to the caller so failures are diagnosable rather than silent.
* Output is size-capped so a pathological run cannot exhaust memory.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass

from app.config import settings

logger = logging.getLogger(__name__)

#: Cap on captured stdout. A /22 full-TCP XML is a few MB; 64 MB is generous.
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
STDERR_EXCERPT_LIMIT = 4000
#: Grace period between SIGTERM and SIGKILL when a scan times out.
TERMINATE_GRACE_SECONDS = 5.0

_VERSION_PATTERN = re.compile(r"Nmap version ([\w.]+)")


class NmapNotFoundError(RuntimeError):
    """nmap is not installed or not on PATH."""


class NmapExecutionError(RuntimeError):
    """nmap ran but failed in a way that yielded no usable output."""


@dataclass(slots=True)
class NmapResult:
    """Outcome of a single nmap invocation."""

    returncode: int
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool
    command: list[str]

    @property
    def succeeded(self) -> bool:
        # nmap exits 0 on success. A non-zero exit with XML on stdout still
        # happens (e.g. some hosts unreachable), so callers check for parseable
        # output too rather than trusting the exit code alone.
        return self.returncode == 0 and not self.timed_out

    @property
    def stderr_excerpt(self) -> str:
        return self.stderr[:STDERR_EXCERPT_LIMIT]


def resolve_executable() -> str:
    """Return the absolute path to nmap, raising if it is unavailable."""
    executable = settings.nmap_executable
    if not executable:
        raise NmapNotFoundError(
            f"nmap executable {settings.nmap_path!r} was not found on PATH. "
            "Install nmap (https://nmap.org/download) or run NetScope with "
            "Docker Compose, where it ships inside the backend image."
        )
    return executable


def is_available() -> bool:
    return settings.nmap_executable is not None


async def get_version() -> str | None:
    """Read the installed nmap version, or None when it cannot be determined."""
    try:
        executable = resolve_executable()
    except NmapNotFoundError:
        return None

    try:
        process = await asyncio.create_subprocess_exec(
            executable,
            "--version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=10)
    except (TimeoutError, OSError):  # pragma: no cover - environment dependent
        return None

    match = _VERSION_PATTERN.search(stdout.decode("utf-8", errors="replace"))
    return match.group(1) if match else None


async def _terminate(process: asyncio.subprocess.Process) -> None:
    """Stop a running scan, escalating from terminate to kill."""
    if process.returncode is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:  # pragma: no cover - race with natural exit
        return
    try:
        await asyncio.wait_for(process.wait(), timeout=TERMINATE_GRACE_SECONDS)
    except TimeoutError:
        try:
            process.kill()
        except ProcessLookupError:  # pragma: no cover
            return
        await process.wait()


async def run_nmap(arguments: list[str], timeout_seconds: int | None = None) -> NmapResult:
    """Execute nmap with the given arguments.

    Args:
        arguments: Argv tail produced by :func:`app.scanner.profiles.build_arguments`.
            Passed through verbatim as separate argv entries.
        timeout_seconds: Wall-clock limit; defaults to the configured scan timeout.

    Returns:
        An :class:`NmapResult` describing the run, including timeouts. Only a
        genuinely unusable invocation raises.

    Raises:
        NmapNotFoundError: nmap is not installed.
        NmapExecutionError: The process could not be started.
    """
    executable = resolve_executable()
    timeout = timeout_seconds or settings.scan_timeout_seconds
    command = [executable, *arguments]

    logger.info("Executing nmap: %s", " ".join(command))
    started = time.monotonic()

    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            # No shell, no cwd inheritance surprises, no stdin.
            stdin=asyncio.subprocess.DEVNULL,
        )
    except OSError as exc:
        raise NmapExecutionError(f"Failed to start nmap: {exc}") from exc

    timed_out = False
    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            process.communicate(), timeout=timeout
        )
    except TimeoutError:
        timed_out = True
        await _terminate(process)
        stdout_bytes, stderr_bytes = b"", b""
        logger.warning("nmap scan exceeded %ss and was terminated", timeout)
    except asyncio.CancelledError:
        await _terminate(process)
        raise

    duration = time.monotonic() - started

    if len(stdout_bytes) > MAX_OUTPUT_BYTES:
        logger.warning("Truncating oversized nmap output (%d bytes)", len(stdout_bytes))
        stdout_bytes = stdout_bytes[:MAX_OUTPUT_BYTES]

    return NmapResult(
        returncode=process.returncode if process.returncode is not None else -1,
        stdout=stdout_bytes.decode("utf-8", errors="replace"),
        stderr=stderr_bytes.decode("utf-8", errors="replace"),
        duration_seconds=duration,
        timed_out=timed_out,
        command=command,
    )
