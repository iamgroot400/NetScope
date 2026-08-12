"""Report generation across JSON, CSV, HTML and PDF."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Scan, ScanProfile, ScanStatus
from app.reports import build_report_data, render_csv, render_html, render_pdf
from app.repositories import scans as scan_repo


@pytest.fixture
def report(db: Session, seeded_scan: Scan):
    scan = scan_repo.get_with_hosts(db, seeded_scan.id)
    return build_report_data(scan, datetime(2024, 8, 12, 12, 0, tzinfo=UTC))


class TestReportData:
    def test_projects_scan_metadata(self, report) -> None:
        assert report.target == "10.0.0.0/29"
        assert report.profile == "service"
        assert report.hosts_up == 2
        assert len(report.hosts) == 2

    def test_hosts_sorted_by_address(self, report) -> None:
        assert [host.ip_address for host in report.hosts] == ["10.0.0.5", "10.0.0.8"]

    def test_open_ports_exclude_filtered(self, report) -> None:
        web = report.hosts[0]
        assert len(web.ports) == 4
        assert len(web.open_ports) == 3

    def test_service_counts(self, report) -> None:
        counts = dict(report.service_counts)
        assert counts["http"] == 2
        assert counts["ssh"] == 1
        assert "mysql" not in counts  # filtered

    def test_duration_display(self, report) -> None:
        assert report.duration_display == "34.72s"

    def test_filename_stem_is_filesystem_safe(self, report) -> None:
        assert "/" not in report.filename_stem
        assert report.filename_stem.startswith("netscope-10.0.0.0-29")


class TestCsvReport:
    def test_one_row_per_port(self, report) -> None:
        rows = list(csv.DictReader(io.StringIO(render_csv(report))))
        assert len(rows) == 5

    def test_columns_and_values(self, report) -> None:
        rows = list(csv.DictReader(io.StringIO(render_csv(report))))
        ssh = next(row for row in rows if row["port"] == "22")
        assert ssh["ip_address"] == "10.0.0.5"
        assert ssh["hostname"] == "web01.lab.local"
        assert ssh["service"] == "ssh"
        assert ssh["product"] == "OpenSSH"
        assert ssh["state"] == "open"

    def test_neutralizes_spreadsheet_formulas(self, db: Session, seeded_scan: Scan) -> None:
        """A hostname starting with '=' must not open as a live formula.

        Hostnames come from PTR records, which the scanned network controls.
        """
        from app.models import Host

        db.add(
            Host(
                scan_id=seeded_scan.id,
                ip_address="10.0.0.11",
                hostname="=cmd|'/c calc'!A1",
                state="up",
            )
        )
        db.commit()

        loaded = scan_repo.get_with_hosts(db, seeded_scan.id)
        output = render_csv(build_report_data(loaded, datetime.now(UTC)))
        row = next(
            row
            for row in csv.DictReader(io.StringIO(output))
            if row["ip_address"] == "10.0.0.11"
        )
        assert row["hostname"].startswith("'=")

    def test_host_without_ports_still_appears(self, db: Session, seeded_scan: Scan) -> None:
        from app.models import Host

        db.add(Host(scan_id=seeded_scan.id, ip_address="10.0.0.9", state="down"))
        db.commit()
        loaded = scan_repo.get_with_hosts(db, seeded_scan.id)
        rows = list(
            csv.DictReader(
                io.StringIO(render_csv(build_report_data(loaded, datetime.now(UTC))))
            )
        )
        assert any(row["ip_address"] == "10.0.0.9" and row["port"] == "" for row in rows)


class TestHtmlReport:
    def test_is_a_complete_document(self, report) -> None:
        html = render_html(report)
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html

    def test_is_self_contained(self, report) -> None:
        """No external assets, so the file works offline and when archived."""
        html = render_html(report)
        assert "<link" not in html
        assert "<script" not in html
        assert "http://" not in html.replace("http://www.w3.org", "")

    def test_contains_scan_and_host_data(self, report) -> None:
        html = render_html(report)
        assert "10.0.0.0/29" in html
        assert "web01.lab.local" in html
        assert "OpenSSH" in html
        assert "3389" in html

    def test_includes_the_responsible_use_notice(self, report) -> None:
        assert "authorized to test" in render_html(report)

    def test_escapes_html_in_scan_data(self, db: Session) -> None:
        """Service banners are attacker-controlled and must not inject markup."""
        scan = Scan(
            target="<img src=x onerror=alert(1)>",
            normalized_target="10.0.0.1",
            profile=ScanProfile.QUICK,
            status=ScanStatus.COMPLETED,
        )
        db.add(scan)
        db.commit()
        loaded = scan_repo.get_with_hosts(db, scan.id)
        html = render_html(build_report_data(loaded, datetime.now(UTC)))
        assert "<img src=x" not in html
        assert "&lt;img src=x" in html


class TestPdfReport:
    def test_produces_a_valid_pdf(self, report) -> None:
        pdf = render_pdf(report)
        assert pdf.startswith(b"%PDF-")
        assert pdf.rstrip().endswith(b"%%EOF")
        assert len(pdf) > 2000

    def test_renders_a_scan_with_no_hosts(self, db: Session) -> None:
        scan = Scan(
            target="10.0.0.1",
            normalized_target="10.0.0.1",
            profile=ScanProfile.QUICK,
            status=ScanStatus.COMPLETED,
        )
        db.add(scan)
        db.commit()
        loaded = scan_repo.get_with_hosts(db, scan.id)
        pdf = render_pdf(build_report_data(loaded, datetime.now(UTC)))
        assert pdf.startswith(b"%PDF-")


class TestExportEndpoints:
    def test_json_export(self, client: TestClient, seeded_scan: Scan) -> None:
        response = client.get(f"/api/scans/{seeded_scan.id}/export/json")
        assert response.status_code == 200
        assert "attachment" in response.headers["content-disposition"]
        assert response.json()["target"] == "10.0.0.0/29"
        assert len(response.json()["hosts"]) == 2

    def test_csv_export(self, client: TestClient, seeded_scan: Scan) -> None:
        response = client.get(f"/api/scans/{seeded_scan.id}/export/csv")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/csv")
        assert ".csv" in response.headers["content-disposition"]
        assert "OpenSSH" in response.text

    def test_html_report_renders_inline(self, client: TestClient, seeded_scan: Scan) -> None:
        response = client.get(f"/api/scans/{seeded_scan.id}/report")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert "content-disposition" not in response.headers
        assert "NetScope" in response.text

    def test_html_report_can_be_downloaded(self, client: TestClient, seeded_scan: Scan) -> None:
        response = client.get(
            f"/api/scans/{seeded_scan.id}/report", params={"download": "true"}
        )
        assert "attachment" in response.headers["content-disposition"]

    def test_pdf_report(self, client: TestClient, seeded_scan: Scan) -> None:
        response = client.get(f"/api/scans/{seeded_scan.id}/report/pdf")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert response.content.startswith(b"%PDF-")

    @pytest.mark.parametrize("path", ["export/json", "export/csv", "report", "report/pdf"])
    def test_exports_404_for_unknown_scan(self, client: TestClient, path: str) -> None:
        assert client.get(f"/api/scans/missing/{path}").status_code == 404
