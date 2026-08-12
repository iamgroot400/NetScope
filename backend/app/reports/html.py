"""Self-contained HTML report.

No external assets: the file can be archived, emailed or opened offline and
still renders identically. Styling targets both screen and print.
"""

from __future__ import annotations

from datetime import datetime
from html import escape

from app.reports.data import ReportData, ReportHost

STYLES = """
*, *::before, *::after { box-sizing: border-box; }
body {
  margin: 0;
  padding: 48px 32px;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  color: #17202b;
  background: #f4f6f9;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
.sheet {
  max-width: 1040px; margin: 0 auto; background: #fff;
  border: 1px solid #dfe4ec; border-radius: 14px; padding: 44px;
  box-shadow: 0 1px 2px rgba(16,24,40,.05);
}
header { border-bottom: 1px solid #e6eaf0; padding-bottom: 26px; margin-bottom: 30px; }
.brand { display: flex; align-items: center; gap: 11px; margin-bottom: 18px; }
.mark {
  width: 30px; height: 30px; border-radius: 8px; background: #0f6fff;
  display: inline-flex; align-items: center; justify-content: center;
  color: #fff; font-weight: 700; font-size: 14px; letter-spacing: -.02em;
}
.brand-name { font-weight: 650; font-size: 15px; letter-spacing: -.01em; }
.brand-sub { color: #667085; font-size: 12.5px; }
h1 { font-size: 25px; margin: 0 0 6px; letter-spacing: -.022em; font-weight: 640; }
.subtitle { color: #667085; font-size: 13.5px; margin: 0; }
h2 {
  font-size: 12px; text-transform: uppercase; letter-spacing: .07em;
  color: #667085; margin: 38px 0 14px; font-weight: 620;
}
.meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 16px 26px; }
.meta div { min-width: 0; }
.meta dt { font-size: 11.5px; color: #667085; text-transform: uppercase; letter-spacing: .05em; }
.meta dd { margin: 3px 0 0; font-size: 14px; font-weight: 520; word-break: break-word; }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 14px; }
.stat { border: 1px solid #e6eaf0; border-radius: 10px; padding: 15px 17px; background: #fbfcfe; }
.stat .value { font-size: 26px; font-weight: 640; letter-spacing: -.025em; font-variant-numeric: tabular-nums; }
.stat .label { font-size: 12px; color: #667085; margin-top: 2px; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
th {
  text-align: left; font-size: 11.5px; text-transform: uppercase; letter-spacing: .05em;
  color: #667085; font-weight: 620; padding: 9px 12px; border-bottom: 1px solid #e6eaf0;
}
td { padding: 9px 12px; border-bottom: 1px solid #f0f2f6; vertical-align: top; }
tbody tr:last-child td { border-bottom: none; }
.mono { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace; font-size: 12.5px; }
.host-card { border: 1px solid #e6eaf0; border-radius: 12px; margin-bottom: 18px; overflow: hidden; }
.host-head {
  display: flex; flex-wrap: wrap; gap: 8px 18px; align-items: baseline;
  padding: 14px 18px; background: #fbfcfe; border-bottom: 1px solid #e6eaf0;
}
.host-ip { font-weight: 640; font-size: 15px; letter-spacing: -.01em; }
.host-detail { color: #667085; font-size: 12.5px; }
.badge {
  display: inline-block; padding: 2px 9px; border-radius: 999px;
  font-size: 11.5px; font-weight: 580; border: 1px solid transparent;
}
.badge-up { background: #e7f6ed; color: #1a7f43; border-color: #c3e9d3; }
.badge-down { background: #f3f4f6; color: #6b7280; border-color: #e2e5ea; }
.badge-open { background: #e7f6ed; color: #1a7f43; border-color: #c3e9d3; }
.badge-filtered { background: #fef6e7; color: #a06105; border-color: #f6e2b8; }
.badge-closed { background: #f3f4f6; color: #6b7280; border-color: #e2e5ea; }
.empty { color: #667085; font-size: 13.5px; padding: 16px 18px; }
.notice {
  margin-top: 34px; padding: 15px 17px; border-radius: 10px;
  background: #fbfcfe; border: 1px solid #e6eaf0; color: #475467; font-size: 12.5px;
}
footer {
  margin-top: 30px; padding-top: 20px; border-top: 1px solid #e6eaf0;
  color: #98a2b3; font-size: 12px; display: flex; justify-content: space-between; gap: 16px;
}
.error { background: #fdecec; border: 1px solid #f7c9c9; color: #a72020;
  padding: 13px 16px; border-radius: 10px; font-size: 13.5px; margin-bottom: 22px; }
@media print {
  body { background: #fff; padding: 0; }
  .sheet { border: none; box-shadow: none; padding: 0; max-width: none; }
  .host-card { break-inside: avoid; }
}
"""


def _fmt_datetime(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S UTC") if value else "—"


def _state_badge(state: str) -> str:
    css = {
        "open": "badge-open",
        "filtered": "badge-filtered",
        "closed": "badge-closed",
        "up": "badge-up",
        "down": "badge-down",
    }.get(state, "badge-closed")
    return f'<span class="badge {css}">{escape(state)}</span>'


def _meta_block(report: ReportData) -> str:
    entries = [
        ("Target", report.target),
        ("Resolved target", report.normalized_target),
        ("Profile", report.profile.replace("_", " ").title()),
        ("Status", report.status.title()),
        ("Started", _fmt_datetime(report.started_at)),
        ("Finished", _fmt_datetime(report.finished_at)),
        ("Duration", report.duration_display),
        ("Nmap version", report.nmap_version or "—"),
        ("Scan ID", report.scan_id),
    ]
    cells = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>"
        for label, value in entries
    )
    return f'<dl class="meta">{cells}</dl>'


def _stats_block(report: ReportData) -> str:
    stats = [
        (report.hosts_up, "Hosts up"),
        (report.hosts_total, "Addresses scanned"),
        (report.open_ports_total, "Open ports"),
        (len(report.service_counts), "Distinct services"),
    ]
    cards = "".join(
        f'<div class="stat"><div class="value">{value}</div>'
        f'<div class="label">{escape(label)}</div></div>'
        for value, label in stats
    )
    return f'<div class="stats">{cards}</div>'


def _summary_tables(report: ReportData) -> str:
    services = report.service_counts[:10]
    ports = report.port_counts

    if not services and not ports:
        return ""

    service_rows = (
        "".join(f"<tr><td>{escape(name)}</td><td>{count}</td></tr>" for name, count in services)
        or '<tr><td colspan="2" class="empty">No services detected.</td></tr>'
    )

    port_rows = (
        "".join(
            f'<tr><td class="mono">{port}</td><td>{count}</td></tr>' for port, count in ports
        )
        or '<tr><td colspan="2" class="empty">No open ports.</td></tr>'
    )

    return f"""
    <h2>Summary statistics</h2>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:26px">
      <div>
        <table>
          <thead><tr><th>Most common services</th><th>Count</th></tr></thead>
          <tbody>{service_rows}</tbody>
        </table>
      </div>
      <div>
        <table>
          <thead><tr><th>Most common ports</th><th>Count</th></tr></thead>
          <tbody>{port_rows}</tbody>
        </table>
      </div>
    </div>
    """


def _host_card(host: ReportHost) -> str:
    details = []
    if host.hostname:
        details.append(escape(host.hostname))
    if host.os_name:
        accuracy = f" ({host.os_accuracy}%)" if host.os_accuracy else ""
        details.append(f"OS: {escape(host.os_name)}{accuracy}")
    if host.mac_address:
        vendor = f" · {escape(host.mac_vendor)}" if host.mac_vendor else ""
        details.append(f"MAC: {escape(host.mac_address)}{vendor}")
    if host.latency_seconds is not None:
        details.append(f"Latency: {host.latency_seconds * 1000:.1f} ms")

    detail_html = (
        f'<span class="host-detail">{" &middot; ".join(details)}</span>' if details else ""
    )

    if host.ports:
        rows = "".join(
            f"<tr>"
            f'<td class="mono">{port.number}</td>'
            f'<td class="mono">{escape(port.protocol)}</td>'
            f"<td>{_state_badge(port.state)}</td>"
            f"<td>{escape(port.service) or '—'}</td>"
            f"<td>{escape(port.version_display) or '—'}</td>"
            f"<td>{escape(port.extra_info) or '—'}</td>"
            f"</tr>"
            for port in host.ports
        )
        body = f"""
        <table>
          <thead><tr>
            <th>Port</th><th>Protocol</th><th>State</th>
            <th>Service</th><th>Version</th><th>Extra info</th>
          </tr></thead>
          <tbody>{rows}</tbody>
        </table>
        """
    else:
        body = '<p class="empty">No ports reported for this host.</p>'

    return f"""
    <div class="host-card">
      <div class="host-head">
        <span class="host-ip">{escape(host.ip_address)}</span>
        {_state_badge(host.state)}
        {detail_html}
      </div>
      {body}
    </div>
    """


def render_html(report: ReportData) -> str:
    """Render the full report as a standalone HTML document."""
    if report.hosts:
        hosts_html = "".join(_host_card(host) for host in report.hosts)
    else:
        hosts_html = (
            '<div class="host-card"><p class="empty">'
            "No hosts responded during this scan."
            "</p></div>"
        )

    error_html = (
        f'<div class="error"><strong>Scan error:</strong> {escape(report.error_message)}</div>'
        if report.error_message
        else ""
    )

    command_html = (
        f'<h2>Command executed</h2><p class="mono">{escape(report.command)}</p>'
        if report.command
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NetScope report — {escape(report.target)}</title>
<style>{STYLES}</style>
</head>
<body>
<div class="sheet">
  <header>
    <div class="brand">
      <span class="mark">N</span>
      <span>
        <span class="brand-name">NetScope</span><br>
        <span class="brand-sub">Network reconnaissance report</span>
      </span>
    </div>
    <h1>Scan of {escape(report.target)}</h1>
    <p class="subtitle">Generated {_fmt_datetime(report.generated_at)}</p>
  </header>

  {error_html}

  <h2>Scan information</h2>
  {_meta_block(report)}

  <h2>Overview</h2>
  {_stats_block(report)}

  {_summary_tables(report)}

  <h2>Hosts and services</h2>
  {hosts_html}

  {command_html}

  <div class="notice">
    <strong>Responsible use.</strong> This report documents a reconnaissance scan
    performed with NetScope. Scans must only be run against systems you own or
    are explicitly authorized to test. NetScope performs no exploitation and
    makes no assertion about whether any observed service is vulnerable.
  </div>

  <footer>
    <span>NetScope · Scan {escape(report.scan_id)}</span>
    <span>{escape((report.nmap_version and f"nmap {report.nmap_version}") or "")}</span>
  </footer>
</div>
</body>
</html>"""
