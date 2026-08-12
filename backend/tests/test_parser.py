"""Nmap XML parsing."""

from __future__ import annotations

import pytest

from app.scanner.parser import NmapParseError, parse_scan_xml

MINIMAL = """<?xml version="1.0"?>
<nmaprun scanner="nmap" start="1723459200" version="7.94">
  <runstats>
    <finished time="1723459210" elapsed="10.0" exit="success"/>
    <hosts up="0" down="1" total="1"/>
  </runstats>
</nmaprun>"""


class TestScanMetadata:
    def test_reads_scan_level_fields(self, sample_xml: str) -> None:
        scan = parse_scan_xml(sample_xml)
        assert scan.nmap_version == "7.94"
        assert scan.elapsed_seconds == pytest.approx(34.72)
        assert scan.exit_status == "success"
        assert scan.hosts_total == 8
        assert scan.hosts_up == 2
        assert "10.0.0.0/29" in scan.command

    def test_converts_epoch_timestamps(self, sample_xml: str) -> None:
        scan = parse_scan_xml(sample_xml)
        assert scan.started_at is not None
        assert scan.finished_at is not None
        assert scan.finished_at > scan.started_at
        assert scan.started_at.tzinfo is not None

    def test_counts_open_ports_across_hosts(self, sample_xml: str) -> None:
        # Four open (22, 80, 443 on .5 and 3389 on .8); the filtered 3306 is excluded.
        assert parse_scan_xml(sample_xml).open_ports_total == 4


class TestHosts:
    def test_parses_every_host_including_down(self, sample_xml: str) -> None:
        scan = parse_scan_xml(sample_xml)
        assert [host.ip_address for host in scan.hosts] == ["10.0.0.5", "10.0.0.8", "10.0.0.9"]

    def test_hosts_sort_numerically_not_lexically(self) -> None:
        xml = """<?xml version="1.0"?><nmaprun version="7.94">
          <host><status state="up"/><address addr="10.0.0.10" addrtype="ipv4"/></host>
          <host><status state="up"/><address addr="10.0.0.9" addrtype="ipv4"/></host>
        </nmaprun>"""
        scan = parse_scan_xml(xml)
        assert [host.ip_address for host in scan.hosts] == ["10.0.0.9", "10.0.0.10"]

    def test_host_details(self, sample_xml: str) -> None:
        host = parse_scan_xml(sample_xml).hosts[0]
        assert host.ip_address == "10.0.0.5"
        assert host.ip_version == 4
        assert host.hostname == "web01.lab.local"
        assert host.state == "up"
        assert host.state_reason == "syn-ack"
        assert host.mac_address == "00:0C:29:AB:CD:EF"
        assert host.mac_vendor == "VMware"

    def test_latency_converts_microseconds_to_seconds(self, sample_xml: str) -> None:
        assert parse_scan_xml(sample_xml).hosts[0].latency_seconds == pytest.approx(0.00042)

    def test_picks_the_highest_accuracy_os_match(self, sample_xml: str) -> None:
        host = parse_scan_xml(sample_xml).hosts[0]
        assert host.os_name == "Linux 4.15 - 5.8"
        assert host.os_accuracy == 92
        assert host.os_family == "Linux"

    def test_down_host_has_no_ports(self, sample_xml: str) -> None:
        down = parse_scan_xml(sample_xml).hosts[2]
        assert down.state == "down"
        assert down.ports == []

    def test_host_without_an_address_is_skipped(self) -> None:
        xml = """<?xml version="1.0"?><nmaprun version="7.94">
          <host><status state="up"/></host>
        </nmaprun>"""
        assert parse_scan_xml(xml).hosts == []


class TestPortsAndServices:
    def test_parses_ports_in_order(self, sample_xml: str) -> None:
        host = parse_scan_xml(sample_xml).hosts[0]
        assert [port.number for port in host.ports] == [22, 80, 443, 3306]

    def test_port_states_and_reasons(self, sample_xml: str) -> None:
        ports = {port.number: port for port in parse_scan_xml(sample_xml).hosts[0].ports}
        assert ports[22].state == "open"
        assert ports[22].reason == "syn-ack"
        assert ports[3306].state == "filtered"
        assert ports[3306].reason == "no-response"

    def test_service_fingerprint(self, sample_xml: str) -> None:
        ssh = parse_scan_xml(sample_xml).hosts[0].ports[0].service
        assert ssh is not None
        assert ssh.name == "ssh"
        assert ssh.product == "OpenSSH"
        assert ssh.version == "8.9p1 Ubuntu 3ubuntu0.4"
        assert ssh.extra_info == "Ubuntu Linux; protocol 2.0"
        assert ssh.confidence == 10

    def test_multiple_cpes_are_joined(self, sample_xml: str) -> None:
        ssh = parse_scan_xml(sample_xml).hosts[0].ports[0].service
        assert ssh is not None
        assert "cpe:/a:openbsd:openssh:8.9p1" in ssh.cpe
        assert "cpe:/o:linux:linux_kernel" in ssh.cpe

    def test_tunnel_is_captured(self, sample_xml: str) -> None:
        https = parse_scan_xml(sample_xml).hosts[0].ports[2]
        assert https.service is not None
        assert https.service.tunnel == "ssl"

    def test_service_with_only_a_table_guess_is_still_recorded(self, sample_xml: str) -> None:
        mysql = parse_scan_xml(sample_xml).hosts[0].ports[3]
        assert mysql.service is not None
        assert mysql.service.name == "mysql"
        assert mysql.service.product is None

    def test_port_without_a_service_element(self) -> None:
        xml = """<?xml version="1.0"?><nmaprun version="7.94">
          <host><status state="up"/><address addr="10.0.0.1" addrtype="ipv4"/>
            <ports><port protocol="tcp" portid="8080"><state state="open"/></port></ports>
          </host>
        </nmaprun>"""
        assert parse_scan_xml(xml).hosts[0].ports[0].service is None

    def test_empty_service_element_is_treated_as_absent(self) -> None:
        xml = """<?xml version="1.0"?><nmaprun version="7.94">
          <host><status state="up"/><address addr="10.0.0.1" addrtype="ipv4"/>
            <ports><port protocol="tcp" portid="8080">
              <state state="open"/><service method="table" conf="3"/>
            </port></ports>
          </host>
        </nmaprun>"""
        assert parse_scan_xml(xml).hosts[0].ports[0].service is None


class TestIPv6:
    def test_ipv6_address_sets_the_version(self) -> None:
        xml = """<?xml version="1.0"?><nmaprun version="7.94">
          <host><status state="up"/><address addr="fd00::1" addrtype="ipv6"/></host>
        </nmaprun>"""
        host = parse_scan_xml(xml).hosts[0]
        assert host.ip_address == "fd00::1"
        assert host.ip_version == 6


class TestMalformedInput:
    @pytest.mark.parametrize("payload", ["", "   ", "not xml at all", "<unclosed>"])
    def test_rejects_unparseable_input(self, payload: str) -> None:
        with pytest.raises(NmapParseError):
            parse_scan_xml(payload)

    def test_rejects_a_non_nmap_document(self) -> None:
        with pytest.raises(NmapParseError, match="nmaprun"):
            parse_scan_xml("<?xml version='1.0'?><other><a/></other>")

    def test_blocks_external_entity_expansion(self) -> None:
        """defusedxml must refuse XXE rather than resolving the entity."""
        xxe = """<?xml version="1.0"?>
        <!DOCTYPE nmaprun [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>
        <nmaprun version="7.94"><host><address addr="&xxe;" addrtype="ipv4"/></host></nmaprun>"""
        with pytest.raises(NmapParseError):
            parse_scan_xml(xxe)


class TestPartialResults:
    def test_scan_with_no_hosts(self) -> None:
        scan = parse_scan_xml(MINIMAL)
        assert scan.hosts == []
        assert scan.hosts_total == 1
        assert scan.hosts_up == 0
        assert scan.open_ports_total == 0

    def test_missing_runstats_falls_back_to_counting(self) -> None:
        """Interrupted scans have no <runstats>; totals still have to be right."""
        xml = """<?xml version="1.0"?><nmaprun version="7.94">
          <host><status state="up"/><address addr="10.0.0.1" addrtype="ipv4"/></host>
          <host><status state="down"/><address addr="10.0.0.2" addrtype="ipv4"/></host>
        </nmaprun>"""
        scan = parse_scan_xml(xml)
        assert scan.hosts_total == 2
        assert scan.hosts_up == 1
