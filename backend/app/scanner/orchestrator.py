"""Scan lifecycle orchestration.

Ties the pieces together: validate → build args → execute → parse → persist.

Scans run as asyncio tasks guarded by a semaphore so a burst of requests cannot
spawn unbounded nmap processes. Database writes happen in a worker thread via
``asyncio.to_thread`` so the synchronous SQLAlchemy session never blocks the
event loop.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.database import session_scope
from app.models import Host, HostState, Port, Scan, ScanProfile, ScanStatus, Service
from app.scanner import runner
from app.scanner.parser import NmapParseError, ParsedScan, parse_scan_xml
from app.scanner.profiles import CustomScanOptions, build_arguments, describe_command
from app.scanner.targets import ValidatedTarget

logger = logging.getLogger(__name__)


class ScanManager:
    """Owns the running-scan set and enforces the concurrency limit."""

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_scans)
        self._tasks: dict[str, asyncio.Task[None]] = {}

    @property
    def active_count(self) -> int:
        return sum(1 for task in self._tasks.values() if not task.done())

    def submit(
        self,
        scan_id: str,
        target: ValidatedTarget,
        profile: ScanProfile,
        custom_options: CustomScanOptions | None,
    ) -> None:
        """Queue a scan for execution and return immediately."""
        task = asyncio.create_task(
            self._run(scan_id, target, profile, custom_options),
            name=f"netscope-scan-{scan_id}",
        )
        self._tasks[scan_id] = task
        task.add_done_callback(lambda _: self._tasks.pop(scan_id, None))

    async def cancel(self, scan_id: str) -> bool:
        """Cancel a running scan. Returns True if a task was actually stopped."""
        task = self._tasks.get(scan_id)
        if task is None or task.done():
            return False
        task.cancel()
        # Awaiting the cancelled task lets its own handler run and mark the
        # scan CANCELLED before this returns.
        with contextlib.suppress(asyncio.CancelledError):
            await task
        return True

    async def shutdown(self) -> None:
        """Cancel every in-flight scan; called on application shutdown."""
        tasks = [task for task in self._tasks.values() if not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _run(
        self,
        scan_id: str,
        target: ValidatedTarget,
        profile: ScanProfile,
        custom_options: CustomScanOptions | None,
    ) -> None:
        async with self._semaphore:
            try:
                await self._execute(scan_id, target, profile, custom_options)
            except asyncio.CancelledError:
                await asyncio.to_thread(
                    _finalize_failure, scan_id, ScanStatus.CANCELLED, "Scan cancelled."
                )
                raise
            except Exception as exc:
                logger.exception("Scan %s failed", scan_id)
                await asyncio.to_thread(_finalize_failure, scan_id, ScanStatus.FAILED, str(exc))

    async def _execute(
        self,
        scan_id: str,
        target: ValidatedTarget,
        profile: ScanProfile,
        custom_options: CustomScanOptions | None,
    ) -> None:
        arguments = build_arguments(target, profile, custom_options)
        executable = runner.resolve_executable()
        command = describe_command(executable, arguments)

        await asyncio.to_thread(_mark_running, scan_id, command)

        result = await runner.run_nmap(arguments)

        if result.timed_out:
            await asyncio.to_thread(
                _finalize_failure,
                scan_id,
                ScanStatus.TIMEOUT,
                f"Scan exceeded the {settings.scan_timeout_seconds}s timeout and was "
                "terminated. Narrow the target range or choose a faster profile.",
                result.stderr_excerpt,
                result.duration_seconds,
            )
            return

        try:
            parsed = parse_scan_xml(result.stdout)
        except NmapParseError as exc:
            # No parseable XML: surface nmap's own stderr, which usually says
            # exactly what went wrong (permissions, unresolvable host, …).
            detail = result.stderr_excerpt.strip() or str(exc)
            await asyncio.to_thread(
                _finalize_failure,
                scan_id,
                ScanStatus.FAILED,
                f"nmap did not return usable results: {detail}",
                result.stderr_excerpt,
                result.duration_seconds,
            )
            return

        await asyncio.to_thread(
            _persist_results, scan_id, parsed, result.duration_seconds, result.stderr_excerpt
        )
        logger.info(
            "Scan %s completed: %d host(s) up, %d open port(s)",
            scan_id,
            parsed.hosts_up,
            parsed.open_ports_total,
        )


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _mark_running(scan_id: str, command: str) -> None:
    with session_scope() as session:
        scan = session.get(Scan, scan_id)
        if scan is None:  # pragma: no cover - deleted mid-flight
            return
        scan.status = ScanStatus.RUNNING
        scan.started_at = _utcnow()
        scan.command = command


def _finalize_failure(
    scan_id: str,
    status: ScanStatus,
    message: str,
    stderr_excerpt: str | None = None,
    duration: float | None = None,
) -> None:
    with session_scope() as session:
        scan = session.get(Scan, scan_id)
        if scan is None:  # pragma: no cover - deleted mid-flight
            return
        scan.status = status
        scan.error_message = message
        scan.stderr_excerpt = stderr_excerpt or scan.stderr_excerpt
        scan.finished_at = _utcnow()
        if duration is not None:
            scan.duration_seconds = duration
        elif scan.started_at is not None:
            scan.duration_seconds = (scan.finished_at - scan.started_at).total_seconds()


def _persist_results(
    scan_id: str,
    parsed: ParsedScan,
    duration: float,
    stderr_excerpt: str,
) -> None:
    with session_scope() as session:
        scan = session.get(Scan, scan_id)
        if scan is None:  # pragma: no cover - deleted mid-flight
            return

        _write_hosts(session, scan, parsed)

        scan.status = ScanStatus.COMPLETED
        scan.nmap_version = parsed.nmap_version
        scan.finished_at = parsed.finished_at or _utcnow()
        scan.duration_seconds = parsed.elapsed_seconds or duration
        scan.hosts_total = parsed.hosts_total
        scan.hosts_up = parsed.hosts_up
        scan.open_ports_total = parsed.open_ports_total
        scan.stderr_excerpt = stderr_excerpt or None
        scan.error_message = None


def _write_hosts(session: Session, scan: Scan, parsed: ParsedScan) -> None:
    """Materialise the parsed tree as Host/Port/Service rows."""
    for parsed_host in parsed.hosts:
        host = Host(
            scan_id=scan.id,
            ip_address=parsed_host.ip_address,
            ip_version=parsed_host.ip_version,
            hostname=parsed_host.hostname,
            state=_host_state(parsed_host.state),
            state_reason=parsed_host.state_reason,
            mac_address=parsed_host.mac_address,
            mac_vendor=parsed_host.mac_vendor,
            os_name=parsed_host.os_name,
            os_family=parsed_host.os_family,
            os_accuracy=parsed_host.os_accuracy,
            latency_seconds=parsed_host.latency_seconds,
            observed_at=parsed_host.observed_at or _utcnow(),
        )
        session.add(host)

        for parsed_port in parsed_host.ports:
            port = Port(
                host=host,
                number=parsed_port.number,
                protocol=parsed_port.protocol,
                state=parsed_port.state,
                reason=parsed_port.reason,
            )
            session.add(port)

            if parsed_port.service is not None:
                session.add(
                    Service(
                        port=port,
                        name=parsed_port.service.name,
                        product=parsed_port.service.product,
                        version=parsed_port.service.version,
                        extra_info=parsed_port.service.extra_info,
                        tunnel=parsed_port.service.tunnel,
                        confidence=parsed_port.service.confidence,
                        cpe=parsed_port.service.cpe,
                    )
                )


def _host_state(value: str) -> HostState:
    try:
        return HostState(value)
    except ValueError:
        return HostState.UNKNOWN


#: Module-level manager shared by the API layer.
scan_manager = ScanManager()
