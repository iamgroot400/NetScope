"""HTTP API behaviour: contracts, validation, error codes and rate limiting."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import settings
from app.core import rate_limit as rate_limit_module
from app.models import Scan, ScanProfile
from app.scanner import orchestrator, runner
from app.scanner.orchestrator import ScanManager
from app.scanner.runner import NmapResult
from app.scanner.targets import validate_target


@pytest.fixture
def nmap_present(monkeypatch: pytest.MonkeyPatch):
    """Pretend nmap is installed without actually running it."""
    monkeypatch.setattr(runner, "is_available", lambda: True)
    monkeypatch.setattr(runner, "resolve_executable", lambda: "/usr/bin/nmap")
    monkeypatch.setattr("app.api.routes.scans.runner.is_available", lambda: True)
    monkeypatch.setattr(
        "app.api.routes.scans.runner.resolve_executable", lambda: "/usr/bin/nmap"
    )


@pytest.fixture
def no_submit(monkeypatch: pytest.MonkeyPatch):
    """Accept scan submissions without spawning a worker task."""
    monkeypatch.setattr(
        "app.api.routes.scans.scan_manager.submit",
        lambda *args, **kwargs: None,
    )


class TestMetaEndpoints:
    def test_health(self, client: TestClient) -> None:
        body = client.get("/api/health").json()
        assert body["database"] is True
        assert body["status"] in {"ok", "degraded"}

    def test_root_advertises_the_docs(self, client: TestClient) -> None:
        assert client.get("/").json()["docs"] == "/docs"

    def test_openapi_schema_is_generated(self, client: TestClient) -> None:
        schema = client.get("/openapi.json").json()
        assert schema["info"]["title"]
        for path in ("/api/scans", "/api/hosts", "/api/services", "/api/statistics"):
            assert path in schema["paths"]

    def test_profiles_expose_all_four(self, client: TestClient) -> None:
        profiles = client.get("/api/profiles").json()
        assert {profile["key"] for profile in profiles} == {
            "quick",
            "service",
            "full_tcp",
            "custom",
        }
        assert all(profile["description"] for profile in profiles)

    def test_scanner_status_reports_policy(self, client: TestClient) -> None:
        body = client.get("/api/scanner/status").json()
        assert body["max_cidr_hosts"] == settings.max_cidr_hosts
        assert body["scan_timeout_seconds"] == settings.scan_timeout_seconds
        assert isinstance(body["nmap_available"], bool)

    def test_security_headers_are_applied(self, client: TestClient) -> None:
        headers = client.get("/api/health").headers
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["X-Frame-Options"] == "DENY"


class TestScanCreationValidation:
    """Bad input must be rejected regardless of whether nmap is installed."""

    @pytest.mark.parametrize(
        "target",
        [
            "10.0.0.5; rm -rf /",
            "$(curl evil.example.com)",
            "10.0.0.5 && id",
            "224.0.0.1",
            "999.999.999.999",
            "",
        ],
    )
    def test_rejects_bad_targets_with_400(self, client: TestClient, target: str) -> None:
        response = client.post(
            "/api/scans", json={"target": target, "profile": "quick", "authorized": True}
        )
        assert response.status_code in (400, 422)
        assert "detail" in response.json()

    def test_requires_the_authorization_attestation(self, client: TestClient) -> None:
        response = client.post(
            "/api/scans", json={"target": "10.0.0.5", "profile": "quick", "authorized": False}
        )
        assert response.status_code == 422
        assert "authorized" in response.json()["detail"].lower()

    def test_missing_authorization_field_is_rejected(self, client: TestClient) -> None:
        response = client.post("/api/scans", json={"target": "10.0.0.5", "profile": "quick"})
        assert response.status_code == 422

    def test_unknown_profile_is_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/api/scans",
            json={"target": "10.0.0.5", "profile": "aggressive-exploit", "authorized": True},
        )
        assert response.status_code == 422

    def test_custom_profile_requires_options(self, client: TestClient, nmap_present) -> None:
        response = client.post(
            "/api/scans", json={"target": "10.0.0.5", "profile": "custom", "authorized": True}
        )
        assert response.status_code == 400
        assert "options" in response.json()["detail"]

    def test_raw_nmap_arguments_cannot_be_smuggled(self, client: TestClient) -> None:
        response = client.post(
            "/api/scans",
            json={
                "target": "10.0.0.5",
                "profile": "custom",
                "authorized": True,
                "options": {"raw_arguments": "-D RND:10 --spoof-mac 0"},
            },
        )
        assert response.status_code == 422

    def test_extra_top_level_fields_are_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/api/scans",
            json={
                "target": "10.0.0.5",
                "profile": "quick",
                "authorized": True,
                "nmap_args": "-sS -O",
            },
        )
        assert response.status_code == 422

    def test_returns_503_when_nmap_is_missing(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("app.api.routes.scans.runner.is_available", lambda: False)
        response = client.post(
            "/api/scans", json={"target": "10.0.0.5", "profile": "quick", "authorized": True}
        )
        assert response.status_code == 503
        assert "nmap" in response.json()["detail"].lower()


class TestScanReachesTheWorker:
    """The submission path with `scan_manager.submit` NOT mocked.

    Every other success-path test replaces `submit` with a no-op, which is
    convenient but hides the one thing that has to work: `submit` calls
    `asyncio.create_task`, and that raises "no running event loop" unless the
    endpoint is `async def`. A sync `def` handler runs in FastAPI's threadpool,
    where there is no loop, so every real scan would 500 while the mocked tests
    stayed green.
    """

    def test_submission_does_not_error(
        self, client: TestClient, nmap_present, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Stub the nmap invocation only — the task creation is under test.
        async def fake_run(_arguments, timeout_seconds=None):
            return NmapResult(
                returncode=0,
                stdout="<?xml version='1.0'?><nmaprun version='7.94'></nmaprun>",
                stderr="",
                duration_seconds=0.01,
                timed_out=False,
                command=["nmap"],
            )

        monkeypatch.setattr(orchestrator.runner, "run_nmap", fake_run)
        monkeypatch.setattr(orchestrator.runner, "resolve_executable", lambda: "/usr/bin/nmap")

        response = client.post(
            "/api/scans", json={"target": "10.0.0.5", "profile": "quick", "authorized": True}
        )

        assert response.status_code == 202, response.text
        assert response.json()["status"] == "queued"

    # submit() builds the coroutine before create_task() rejects it, so Python
    # warns that it was never awaited. That is inherent to what is being proven.
    @pytest.mark.filterwarnings("ignore:coroutine .* was never awaited:RuntimeWarning")
    def test_submit_requires_a_running_event_loop(self) -> None:
        """Document the constraint directly, so the reason is not lost."""
        manager = ScanManager()
        with pytest.raises(RuntimeError, match="no running event loop"):
            manager.submit("scan-id", validate_target("10.0.0.5"), ScanProfile.QUICK, None)


class TestScanCreationSuccess:
    def test_accepts_a_valid_scan(self, client: TestClient, nmap_present, no_submit) -> None:
        response = client.post(
            "/api/scans", json={"target": "10.0.0.5", "profile": "quick", "authorized": True}
        )
        assert response.status_code == 202
        body = response.json()
        assert body["status"] == "queued"
        assert body["target"] == "10.0.0.5"
        assert body["command"].startswith("/usr/bin/nmap")
        assert body["hosts"] == []

    def test_normalizes_the_target(self, client: TestClient, nmap_present, no_submit) -> None:
        body = client.post(
            "/api/scans",
            json={"target": "10.0.0.37/24", "profile": "quick", "authorized": True},
        ).json()
        assert body["normalized_target"] == "10.0.0.0/24"

    def test_custom_options_are_stored(
        self, client: TestClient, nmap_present, no_submit
    ) -> None:
        body = client.post(
            "/api/scans",
            json={
                "target": "10.0.0.5",
                "profile": "custom",
                "authorized": True,
                "options": {"port_selection": "custom", "port_spec": "22,80", "timing": "T2"},
            },
        ).json()
        assert body["custom_options"]["port_spec"] == "22,80"
        assert "-p 22,80" in body["command"]


class TestScanRetrieval:
    def test_get_scan_returns_full_results(self, client: TestClient, seeded_scan: Scan) -> None:
        body = client.get(f"/api/scans/{seeded_scan.id}").json()
        assert body["target"] == "10.0.0.0/29"
        assert len(body["hosts"]) == 2

        web = next(host for host in body["hosts"] if host["ip_address"] == "10.0.0.5")
        assert web["hostname"] == "web01.lab.local"
        assert len(web["ports"]) == 4
        ssh = next(port for port in web["ports"] if port["number"] == 22)
        assert ssh["service"]["name"] == "ssh"
        assert ssh["service"]["product"] == "OpenSSH"

    def test_timestamps_are_timezone_aware(self, client: TestClient, seeded_scan: Scan) -> None:
        """Naive timestamps would render in the browser's local time."""
        created = client.get(f"/api/scans/{seeded_scan.id}").json()["created_at"]
        assert created.endswith("Z") or "+" in created[10:]

    def test_unknown_scan_returns_404(self, client: TestClient) -> None:
        assert client.get("/api/scans/does-not-exist").status_code == 404

    def test_list_is_paginated(self, client: TestClient, seeded_scan: Scan) -> None:
        body = client.get("/api/scans", params={"limit": 10}).json()
        assert body["total"] == 1
        assert body["limit"] == 10
        assert body["items"][0]["id"] == seeded_scan.id
        # Summaries stay light — no host payload in the list view.
        assert "hosts" not in body["items"][0]

    def test_list_filters_by_status(self, client: TestClient, seeded_scan: Scan) -> None:
        assert client.get("/api/scans", params={"status": "completed"}).json()["total"] == 1
        assert client.get("/api/scans", params={"status": "failed"}).json()["total"] == 0

    def test_list_search_matches_target(self, client: TestClient, seeded_scan: Scan) -> None:
        assert client.get("/api/scans", params={"search": "10.0.0"}).json()["total"] == 1
        assert client.get("/api/scans", params={"search": "192.168"}).json()["total"] == 0


class TestScanDeletion:
    def test_delete_removes_the_scan_and_its_results(
        self, client: TestClient, db: Session, seeded_scan: Scan
    ) -> None:
        from app.models import Host, Port, Service

        assert client.delete(f"/api/scans/{seeded_scan.id}").status_code == 204
        assert client.get(f"/api/scans/{seeded_scan.id}").status_code == 404

        db.expire_all()
        assert db.query(Host).count() == 0
        assert db.query(Port).count() == 0
        assert db.query(Service).count() == 0

    def test_deleting_an_unknown_scan_returns_404(self, client: TestClient) -> None:
        assert client.delete("/api/scans/nope").status_code == 404

    def test_cancelling_a_finished_scan_returns_409(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        response = client.post(f"/api/scans/{seeded_scan.id}/cancel")
        assert response.status_code == 409
        assert "completed" in response.json()["detail"]


class TestHostEndpoints:
    def test_list_hosts(self, client: TestClient, seeded_scan: Scan) -> None:
        body = client.get("/api/hosts").json()
        assert body["total"] == 2
        addresses = {item["ip_address"] for item in body["items"]}
        assert addresses == {"10.0.0.5", "10.0.0.8"}

    def test_open_port_counts_exclude_filtered(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        items = {item["ip_address"]: item for item in client.get("/api/hosts").json()["items"]}
        assert items["10.0.0.5"]["open_port_count"] == 3  # 22, 80, 443 — not filtered 3306
        assert items["10.0.0.8"]["open_port_count"] == 1

    def test_host_search(self, client: TestClient, seeded_scan: Scan) -> None:
        assert client.get("/api/hosts", params={"search": "web01"}).json()["total"] == 1
        assert client.get("/api/hosts", params={"search": "nothing"}).json()["total"] == 0

    def test_host_detail_aggregates_scans(self, client: TestClient, seeded_scan: Scan) -> None:
        body = client.get("/api/hosts/10.0.0.5").json()
        assert body["hostname"] == "web01.lab.local"
        assert body["os_name"] == "Linux 4.15 - 5.8"
        assert body["scan_count"] == 1
        assert body["open_port_count"] == 3
        assert len(body["ports"]) == 4
        assert len(body["scans"]) == 1

    def test_unknown_host_returns_404(self, client: TestClient) -> None:
        assert client.get("/api/hosts/10.99.99.99").status_code == 404

    def test_malformed_ip_in_path_returns_400(self, client: TestClient) -> None:
        assert client.get("/api/hosts/not-an-ip-at-all!").status_code in (400, 404)

    def test_cidr_cannot_reach_the_host_route(self, client: TestClient) -> None:
        """An encoded slash is decoded during routing, so no route matches."""
        assert client.get("/api/hosts/10.0.0.0%2F24").status_code == 404

    def test_host_path_validator_rejects_a_range(self) -> None:
        """Defence in depth: the handler refuses a range even if one arrives."""
        from fastapi import HTTPException

        from app.api.routes.hosts import _validate_ip_path_param

        with pytest.raises(HTTPException) as excinfo:
            _validate_ip_path_param("10.0.0.0/24")
        assert excinfo.value.status_code == 400
        assert "single address" in excinfo.value.detail


class TestNotes:
    def test_note_lifecycle(self, client: TestClient, seeded_scan: Scan) -> None:
        created = client.post(
            "/api/hosts/10.0.0.5/notes",
            json={"body": "Investigate HTTP service during HTB lab."},
        )
        assert created.status_code == 201
        note_id = created.json()["id"]
        assert created.json()["body"] == "Investigate HTTP service during HTB lab."

        listed = client.get("/api/hosts/10.0.0.5/notes").json()
        assert len(listed) == 1

        updated = client.put(
            f"/api/hosts/10.0.0.5/notes/{note_id}", json={"body": "Checked — nginx 1.18."}
        )
        assert updated.json()["body"] == "Checked — nginx 1.18."

        assert client.delete(f"/api/hosts/10.0.0.5/notes/{note_id}").status_code == 204
        assert client.get("/api/hosts/10.0.0.5/notes").json() == []

    def test_empty_note_is_rejected(self, client: TestClient, seeded_scan: Scan) -> None:
        assert client.post("/api/hosts/10.0.0.5/notes", json={"body": ""}).status_code == 422

    def test_note_from_another_host_is_not_reachable(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        note_id = client.post("/api/hosts/10.0.0.5/notes", json={"body": "x"}).json()["id"]
        assert client.delete(f"/api/hosts/10.0.0.8/notes/{note_id}").status_code == 404


class TestServicesAndStatistics:
    def test_services_aggregate(self, client: TestClient, seeded_scan: Scan) -> None:
        services = {item["name"]: item for item in client.get("/api/services").json()}
        assert services["http"]["count"] == 2
        assert services["http"]["ports"] == [80, 443]
        assert "nginx" in services["http"]["products"]
        # Filtered ports are excluded from the service inventory.
        assert "mysql" not in services

    def test_statistics_reflect_seeded_data(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        stats = client.get("/api/statistics").json()
        assert stats["total_scans"] == 1
        assert stats["completed_scans"] == 1
        assert stats["unique_hosts"] == 2
        assert stats["hosts_up"] == 2
        assert stats["open_ports"] == 4
        assert stats["os_guesses"] == 2
        assert len(stats["recent_scans"]) == 1

    def test_statistics_are_empty_without_data(self, client: TestClient) -> None:
        """No scans must mean genuine zeros, never placeholder numbers."""
        stats = client.get("/api/statistics").json()
        assert stats["total_scans"] == 0
        assert stats["unique_hosts"] == 0
        assert stats["top_ports"] == []
        assert stats["risk_indicators"] == []

    def test_top_ports_are_ranked(self, client: TestClient, seeded_scan: Scan) -> None:
        ports = client.get("/api/statistics").json()["top_ports"]
        assert {item["port"] for item in ports} == {22, 80, 443, 3389}

    def test_risk_indicators_flag_exposed_rdp(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        indicators = client.get("/api/statistics").json()["risk_indicators"]
        titles = " ".join(item["title"] for item in indicators)
        assert "Remote Desktop" in titles
        rdp = next(item for item in indicators if "Remote Desktop" in item["title"])
        assert rdp["hosts"] == ["10.0.0.8"]

    def test_risk_indicators_flag_cleartext_http(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        indicators = client.get("/api/statistics").json()["risk_indicators"]
        assert any("http" in item["title"] for item in indicators)


class TestGraph:
    def test_graph_contains_network_host_and_port_nodes(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        graph = client.get("/api/graph", params={"scan_id": seeded_scan.id}).json()
        kinds = [node["type"] for node in graph["nodes"]]
        assert kinds.count("network") == 1
        assert kinds.count("host") == 2
        assert kinds.count("port") == 4  # open ports only

    def test_every_edge_connects_real_nodes(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        graph = client.get("/api/graph", params={"scan_id": seeded_scan.id}).json()
        ids = {node["id"] for node in graph["nodes"]}
        for edge in graph["edges"]:
            assert edge["source"] in ids
            assert edge["target"] in ids

    def test_port_nodes_carry_service_detail(
        self, client: TestClient, seeded_scan: Scan
    ) -> None:
        graph = client.get("/api/graph", params={"scan_id": seeded_scan.id}).json()
        ssh = next(node for node in graph["nodes"] if node.get("port") == 22)
        assert ssh["service"] == "ssh"
        assert ssh["product"] == "OpenSSH"

    def test_unknown_scan_returns_404(self, client: TestClient) -> None:
        assert client.get("/api/graph", params={"scan_id": "nope"}).status_code == 404

    def test_empty_graph_has_only_the_root(self, client: TestClient) -> None:
        graph = client.get("/api/graph").json()
        assert len(graph["nodes"]) == 1
        assert graph["edges"] == []


class TestRateLimiting:
    def test_scan_creation_is_rate_limited(
        self, client: TestClient, restore_settings: None, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        settings.rate_limit_enabled = True
        limiter = rate_limit_module.scan_limiter
        monkeypatch.setattr(limiter, "max_requests", 3)
        limiter.reset()

        payload = {"target": "10.0.0.5", "profile": "quick", "authorized": True}
        statuses = [client.post("/api/scans", json=payload).status_code for _ in range(5)]

        assert statuses[-1] == 429
        assert statuses.count(429) == 2

    def test_rate_limited_response_includes_retry_after(
        self, client: TestClient, restore_settings: None, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        settings.rate_limit_enabled = True
        limiter = rate_limit_module.scan_limiter
        monkeypatch.setattr(limiter, "max_requests", 1)
        limiter.reset()

        payload = {"target": "10.0.0.5", "profile": "quick", "authorized": True}
        client.post("/api/scans", json=payload)
        blocked = client.post("/api/scans", json=payload)

        assert blocked.status_code == 429
        assert int(blocked.headers["Retry-After"]) >= 1

    def test_reads_are_not_blocked_by_the_scan_budget(
        self, client: TestClient, restore_settings: None, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        settings.rate_limit_enabled = True
        monkeypatch.setattr(rate_limit_module.scan_limiter, "max_requests", 1)
        rate_limit_module.scan_limiter.reset()
        rate_limit_module.general_limiter.reset()

        payload = {"target": "10.0.0.5", "profile": "quick", "authorized": True}
        client.post("/api/scans", json=payload)
        client.post("/api/scans", json=payload)

        assert client.get("/api/statistics").status_code == 200
