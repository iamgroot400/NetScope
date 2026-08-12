"""PDF report built with ReportLab's platypus layout engine.

ReportLab is pure Python, so the PDF path needs no system libraries — the
backend image stays small and the build stays portable.
"""

from __future__ import annotations

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.reports.data import ReportData, ReportHost

INK = colors.HexColor("#17202b")
MUTED = colors.HexColor("#667085")
LINE = colors.HexColor("#e6eaf0")
ACCENT = colors.HexColor("#0f6fff")
SURFACE = colors.HexColor("#fbfcfe")
OPEN = colors.HexColor("#1a7f43")
FILTERED = colors.HexColor("#a06105")

PAGE_MARGIN = 16 * mm
CONTENT_WIDTH = A4[0] - 2 * PAGE_MARGIN
#: Hosts beyond this are summarised rather than fully expanded, so a /22 sweep
#: does not produce a 400-page document.
MAX_DETAILED_HOSTS = 60


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "NSTitle",
            parent=base["Title"],
            fontSize=19,
            leading=23,
            textColor=INK,
            alignment=TA_LEFT,
            spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "NSSubtitle",
            parent=base["Normal"],
            fontSize=9.5,
            leading=13,
            textColor=MUTED,
        ),
        "section": ParagraphStyle(
            "NSSection",
            parent=base["Heading2"],
            fontSize=8.5,
            leading=11,
            textColor=MUTED,
            spaceBefore=15,
            spaceAfter=6,
            fontName="Helvetica-Bold",
        ),
        "host": ParagraphStyle(
            "NSHost",
            parent=base["Heading3"],
            fontSize=11.5,
            leading=14,
            textColor=INK,
            spaceBefore=0,
            spaceAfter=1,
        ),
        "body": ParagraphStyle(
            "NSBody",
            parent=base["Normal"],
            fontSize=9,
            leading=12.5,
            textColor=INK,
        ),
        "muted": ParagraphStyle(
            "NSMuted",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11.5,
            textColor=MUTED,
        ),
        "mono": ParagraphStyle(
            "NSMono",
            parent=base["Normal"],
            fontSize=8,
            leading=11,
            textColor=INK,
            fontName="Courier",
        ),
        "cell": ParagraphStyle(
            "NSCell",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11,
            textColor=INK,
        ),
    }


def _fmt_datetime(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S UTC") if value else "—"


def _header_footer(canvas, doc) -> None:
    """Draw the running header rule and the page footer."""
    canvas.saveState()
    width, height = A4

    canvas.setFillColor(ACCENT)
    canvas.rect(PAGE_MARGIN, height - PAGE_MARGIN + 4 * mm, 9, 9, stroke=0, fill=1)
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(PAGE_MARGIN + 13, height - PAGE_MARGIN + 4 * mm + 1.5, "NetScope")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(
        width - PAGE_MARGIN,
        height - PAGE_MARGIN + 4 * mm + 1.5,
        "Network reconnaissance report",
    )
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(
        PAGE_MARGIN,
        height - PAGE_MARGIN + 2 * mm,
        width - PAGE_MARGIN,
        height - PAGE_MARGIN + 2 * mm,
    )

    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        PAGE_MARGIN,
        PAGE_MARGIN - 6 * mm,
        "Authorized reconnaissance only. NetScope performs no exploitation.",
    )
    canvas.drawRightString(width - PAGE_MARGIN, PAGE_MARGIN - 6 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _kv_table(rows: list[tuple[str, str]], styles: dict) -> Table:
    data = [
        [
            Paragraph(label, styles["muted"]),
            Paragraph(value or "—", styles["body"]),
        ]
        for label, value in rows
    ]
    table = Table(data, colWidths=[38 * mm, CONTENT_WIDTH - 38 * mm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
            ]
        )
    )
    return table


def _stat_row(report: ReportData, styles: dict) -> Table:
    stats = [
        (str(report.hosts_up), "Hosts up"),
        (str(report.hosts_total), "Addresses scanned"),
        (str(report.open_ports_total), "Open ports"),
        (str(len(report.service_counts)), "Distinct services"),
        (report.duration_display, "Duration"),
    ]
    value_style = ParagraphStyle(
        "NSStatValue", parent=styles["body"], fontSize=15, leading=18, fontName="Helvetica-Bold"
    )
    data = [
        [Paragraph(value, value_style) for value, _ in stats],
        [Paragraph(label, styles["muted"]) for _, label in stats],
    ]
    column = CONTENT_WIDTH / len(stats)
    table = Table(data, colWidths=[column] * len(stats))
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
                ("BOX", (0, 0), (-1, -1), 0.5, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
                ("TOPPADDING", (0, 1), (-1, 1), 0),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return table


def _summary_table(report: ReportData, styles: dict) -> list:
    services = report.service_counts[:8]
    if not services:
        return []

    header = ["Service", "Open ports", "Top ports"]
    port_lookup: dict[str, list[int]] = {}
    for host in report.hosts:
        for port in host.open_ports:
            port_lookup.setdefault(port.service or "unknown", []).append(port.number)

    rows = [[Paragraph(f"<b>{text}</b>", styles["cell"]) for text in header]]
    for name, count in services:
        ports = sorted(set(port_lookup.get(name, [])))[:6]
        rows.append(
            [
                Paragraph(name, styles["cell"]),
                Paragraph(str(count), styles["cell"]),
                Paragraph(", ".join(str(port) for port in ports) or "—", styles["cell"]),
            ]
        )

    table = Table(
        rows, colWidths=[CONTENT_WIDTH * 0.4, CONTENT_WIDTH * 0.2, CONTENT_WIDTH * 0.4]
    )
    table.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
                ("LINEBELOW", (0, 1), (-1, -2), 0.3, colors.HexColor("#f0f2f6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return [Paragraph("SUMMARY BY SERVICE", styles["section"]), table]


def _host_block(host: ReportHost, styles: dict) -> list:
    meta_parts = []
    if host.hostname:
        meta_parts.append(host.hostname)
    if host.os_name:
        accuracy = f" ({host.os_accuracy}%)" if host.os_accuracy else ""
        meta_parts.append(f"OS: {host.os_name}{accuracy}")
    if host.mac_address:
        meta_parts.append(
            f"MAC: {host.mac_address}" + (f" ({host.mac_vendor})" if host.mac_vendor else "")
        )
    if host.latency_seconds is not None:
        meta_parts.append(f"Latency: {host.latency_seconds * 1000:.1f} ms")

    flow: list = [
        Paragraph(
            f"{host.ip_address} &nbsp;<font size=8 color='#667085'>{host.state}</font>",
            styles["host"],
        ),
    ]
    if meta_parts:
        flow.append(Paragraph(" &middot; ".join(meta_parts), styles["muted"]))
    flow.append(Spacer(1, 4))

    if not host.ports:
        flow.append(Paragraph("No ports reported for this host.", styles["muted"]))
        flow.append(Spacer(1, 9))
        return flow

    header = ["Port", "Proto", "State", "Service", "Version", "Extra info"]
    rows = [[Paragraph(f"<b>{text}</b>", styles["cell"]) for text in header]]
    state_colors: list[tuple] = []

    for index, port in enumerate(host.ports, start=1):
        rows.append(
            [
                Paragraph(str(port.number), styles["cell"]),
                Paragraph(port.protocol, styles["cell"]),
                Paragraph(port.state, styles["cell"]),
                Paragraph(port.service or "—", styles["cell"]),
                Paragraph(port.version_display or "—", styles["cell"]),
                Paragraph(port.extra_info or "—", styles["cell"]),
            ]
        )
        if port.state == "open":
            state_colors.append(("TEXTCOLOR", (2, index), (2, index), OPEN))
        elif port.state == "filtered":
            state_colors.append(("TEXTCOLOR", (2, index), (2, index), FILTERED))

    widths = [CONTENT_WIDTH * ratio for ratio in (0.09, 0.09, 0.12, 0.18, 0.29, 0.23)]
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
                ("LINEBELOW", (0, 1), (-1, -2), 0.3, colors.HexColor("#f0f2f6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                *state_colors,
            ]
        )
    )
    flow.append(table)
    flow.append(Spacer(1, 11))
    return flow


def render_pdf(report: ReportData) -> bytes:
    """Render the report as a PDF document."""
    styles = _styles()
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=PAGE_MARGIN,
        rightMargin=PAGE_MARGIN,
        topMargin=PAGE_MARGIN + 8 * mm,
        bottomMargin=PAGE_MARGIN,
        title=f"NetScope report — {report.target}",
        author="NetScope",
        subject=f"Network reconnaissance scan of {report.target}",
    )

    flow: list = [
        Paragraph(f"Scan of {report.target}", styles["title"]),
        Paragraph(f"Generated {_fmt_datetime(report.generated_at)}", styles["subtitle"]),
        Spacer(1, 10),
        HRFlowable(width="100%", thickness=0.5, color=LINE, spaceAfter=12),
    ]

    if report.error_message:
        flow.extend(
            [
                Paragraph(f"<b>Scan error:</b> {report.error_message}", styles["body"]),
                Spacer(1, 10),
            ]
        )

    flow.append(Paragraph("SCAN INFORMATION", styles["section"]))
    flow.append(
        _kv_table(
            [
                ("Target", report.target),
                ("Resolved target", report.normalized_target),
                ("Profile", report.profile.replace("_", " ").title()),
                ("Status", report.status.title()),
                ("Started", _fmt_datetime(report.started_at)),
                ("Finished", _fmt_datetime(report.finished_at)),
                ("Nmap version", report.nmap_version),
                ("Scan ID", report.scan_id),
            ],
            styles,
        )
    )

    flow.append(Paragraph("OVERVIEW", styles["section"]))
    flow.append(_stat_row(report, styles))
    flow.extend(_summary_table(report, styles))

    flow.append(Paragraph("HOSTS AND SERVICES", styles["section"]))
    if report.hosts:
        for host in report.hosts[:MAX_DETAILED_HOSTS]:
            flow.append(KeepTogether(_host_block(host, styles)))
        remaining = len(report.hosts) - MAX_DETAILED_HOSTS
        if remaining > 0:
            flow.append(
                Paragraph(
                    f"{remaining} further host(s) omitted from this PDF for length. "
                    "Export JSON or CSV for the complete dataset.",
                    styles["muted"],
                )
            )
    else:
        flow.append(Paragraph("No hosts responded during this scan.", styles["muted"]))

    if report.command:
        flow.append(PageBreak())
        flow.append(Paragraph("COMMAND EXECUTED", styles["section"]))
        flow.append(Paragraph(report.command, styles["mono"]))

    flow.append(Spacer(1, 14))
    flow.append(HRFlowable(width="100%", thickness=0.5, color=LINE, spaceAfter=8))
    flow.append(
        Paragraph(
            "<b>Responsible use.</b> This report documents a reconnaissance scan "
            "performed with NetScope. Scans must only be run against systems you "
            "own or are explicitly authorized to test. NetScope performs no "
            "exploitation and makes no assertion about whether any observed "
            "service is vulnerable.",
            styles["muted"],
        )
    )

    document.build(flow, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return buffer.getvalue()
