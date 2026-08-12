"""CSV export: one row per observed port."""

from __future__ import annotations

import csv
import io

from app.reports.data import ReportData

COLUMNS = [
    "scan_id",
    "target",
    "profile",
    "scan_started",
    "ip_address",
    "hostname",
    "host_state",
    "mac_address",
    "mac_vendor",
    "os_name",
    "os_accuracy",
    "port",
    "protocol",
    "state",
    "service",
    "product",
    "version",
    "extra_info",
]

#: Values beginning with these are interpreted as formulas by spreadsheet apps.
#: Prefixing with a single quote neutralises CSV injection without mangling the
#: data for non-spreadsheet consumers.
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize(value: object) -> str:
    text = "" if value is None else str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def render_csv(report: ReportData) -> str:
    """Render the report as CSV. Hosts with no ports still get a row."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)

    started = report.started_at.isoformat() if report.started_at else ""

    for host in report.hosts:
        base = [
            report.scan_id,
            report.target,
            report.profile,
            started,
            host.ip_address,
            host.hostname,
            host.state,
            host.mac_address,
            host.mac_vendor,
            host.os_name,
            host.os_accuracy if host.os_accuracy is not None else "",
        ]

        # A host with no ports still gets a row — "this address responded but
        # exposed nothing" is a result, and dropping it would silently shrink
        # the export.
        if not host.ports:
            writer.writerow([_sanitize(value) for value in [*base, "", "", "", "", "", "", ""]])
            continue

        for port in host.ports:
            writer.writerow(
                [
                    _sanitize(value)
                    for value in [
                        *base,
                        port.number,
                        port.protocol,
                        port.state,
                        port.service,
                        port.product,
                        port.version,
                        port.extra_info,
                    ]
                ]
            )

    return buffer.getvalue()
