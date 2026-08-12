"""Nmap argument construction and the option denylist."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import settings
from app.models import ScanProfile
from app.scanner.profiles import (
    FORBIDDEN_ARGUMENTS,
    ArgumentBuildError,
    CustomScanOptions,
    PortSelection,
    ScanTechnique,
    TimingTemplate,
    build_arguments,
    describe_command,
)
from app.scanner.targets import validate_target


@pytest.fixture
def target():
    return validate_target("10.0.0.5")


class TestBuiltInProfiles:
    @pytest.mark.parametrize(
        "profile", [ScanProfile.QUICK, ScanProfile.SERVICE, ScanProfile.FULL_TCP]
    )
    def test_target_is_the_final_argument(self, profile: ScanProfile, target) -> None:
        args = build_arguments(target, profile)
        assert args[-1] == "10.0.0.5"

    @pytest.mark.parametrize(
        "profile", [ScanProfile.QUICK, ScanProfile.SERVICE, ScanProfile.FULL_TCP]
    )
    def test_always_requests_xml_on_stdout(self, profile: ScanProfile, target) -> None:
        """Results are parsed from XML, never scraped from terminal output."""
        args = build_arguments(target, profile)
        assert args[args.index("-oX") + 1] == "-"

    @pytest.mark.parametrize(
        "profile", [ScanProfile.QUICK, ScanProfile.SERVICE, ScanProfile.FULL_TCP]
    )
    def test_host_timeout_is_always_applied(self, profile: ScanProfile, target) -> None:
        args = build_arguments(target, profile)
        assert "--host-timeout" in args
        assert args[args.index("--host-timeout") + 1].endswith("s")

    def test_quick_uses_fast_port_set(self, target) -> None:
        assert "-F" in build_arguments(target, ScanProfile.QUICK)

    def test_service_enables_version_detection(self, target) -> None:
        args = build_arguments(target, ScanProfile.SERVICE)
        assert "-sV" in args
        assert args[args.index("--top-ports") + 1] == "1000"

    def test_full_tcp_scans_every_port(self, target) -> None:
        args = build_arguments(target, ScanProfile.FULL_TCP)
        assert "-p-" in args
        assert "-sV" in args

    def test_ipv6_target_adds_the_ipv6_flag(self) -> None:
        args = build_arguments(validate_target("fd00::1"), ScanProfile.QUICK)
        assert "-6" in args

    def test_ipv4_target_omits_the_ipv6_flag(self, target) -> None:
        assert "-6" not in build_arguments(target, ScanProfile.QUICK)


class TestPrivilegeHandling:
    def test_unprivileged_forces_connect_scan(self, target, restore_settings: None) -> None:
        settings.enable_privileged_scans = False
        assert "-sT" in build_arguments(target, ScanProfile.QUICK)

    def test_syn_scan_downgrades_when_unprivileged(
        self, target, restore_settings: None
    ) -> None:
        settings.enable_privileged_scans = False
        options = CustomScanOptions(technique=ScanTechnique.TCP_SYN)
        args = build_arguments(target, ScanProfile.CUSTOM, options)
        assert "-sS" not in args
        assert "-sT" in args

    def test_syn_scan_used_when_privileged(self, target, restore_settings: None) -> None:
        settings.enable_privileged_scans = True
        options = CustomScanOptions(technique=ScanTechnique.TCP_SYN)
        args = build_arguments(target, ScanProfile.CUSTOM, options)
        assert "-sS" in args

    def test_os_detection_requires_privileges(self, target, restore_settings: None) -> None:
        settings.enable_privileged_scans = False
        options = CustomScanOptions(os_detection=True)
        assert "-O" not in build_arguments(target, ScanProfile.CUSTOM, options)

        settings.enable_privileged_scans = True
        assert "-O" in build_arguments(target, ScanProfile.CUSTOM, options)


class TestCustomProfile:
    def test_defaults_produce_a_usable_scan(self, target) -> None:
        args = build_arguments(target, ScanProfile.CUSTOM, CustomScanOptions())
        assert "-sV" in args
        assert "-T3" in args
        assert args[-1] == "10.0.0.5"

    @pytest.mark.parametrize(
        ("selection", "expected"),
        [
            (PortSelection.TOP_100, "-F"),
            (PortSelection.ALL, "-p-"),
        ],
    )
    def test_port_selection(self, target, selection: PortSelection, expected: str) -> None:
        options = CustomScanOptions(port_selection=selection)
        assert expected in build_arguments(target, ScanProfile.CUSTOM, options)

    def test_custom_port_spec_is_passed_through(self, target) -> None:
        options = CustomScanOptions(
            port_selection=PortSelection.CUSTOM, port_spec="22,80,8000-8100"
        )
        args = build_arguments(target, ScanProfile.CUSTOM, options)
        assert args[args.index("-p") + 1] == "22,80,8000-8100"

    def test_custom_port_selection_requires_a_spec(self, target) -> None:
        options = CustomScanOptions(port_selection=PortSelection.CUSTOM, port_spec=None)
        with pytest.raises(ArgumentBuildError, match="port specification is required"):
            build_arguments(target, ScanProfile.CUSTOM, options)

    def test_timing_template(self, target) -> None:
        options = CustomScanOptions(timing=TimingTemplate.AGGRESSIVE)
        assert "-T4" in build_arguments(target, ScanProfile.CUSTOM, options)

    def test_skip_host_discovery(self, target) -> None:
        options = CustomScanOptions(skip_host_discovery=True)
        assert "-Pn" in build_arguments(target, ScanProfile.CUSTOM, options)

    def test_safe_scripts_use_the_safe_category_only(self, target) -> None:
        options = CustomScanOptions(safe_scripts=True)
        assert "--script=safe" in build_arguments(target, ScanProfile.CUSTOM, options)

    def test_version_intensity_is_forwarded(self, target) -> None:
        options = CustomScanOptions(service_detection=True, version_intensity=2)
        args = build_arguments(target, ScanProfile.CUSTOM, options)
        assert args[args.index("--version-intensity") + 1] == "2"


class TestCustomOptionValidation:
    @pytest.mark.parametrize(
        "spec",
        [
            "22; rm -rf /",
            "$(id)",
            "22,abc",
            "0",
            "65536",
            "100-50",
            "22-",
            "-80",
            "22,,80",
            "1-2-3",
        ],
    )
    def test_rejects_malformed_port_specs(self, spec: str) -> None:
        with pytest.raises(ValidationError):
            CustomScanOptions(port_selection=PortSelection.CUSTOM, port_spec=spec)

    @pytest.mark.parametrize("spec", ["22", "22,80,443", "1-1024", "22,80,8000-8100"])
    def test_accepts_valid_port_specs(self, spec: str) -> None:
        assert CustomScanOptions(port_spec=spec).port_spec == spec

    def test_rejects_too_many_entries(self) -> None:
        spec = ",".join(str(port) for port in range(1, 67))  # 66 entries
        with pytest.raises(ValidationError, match="port entries"):
            CustomScanOptions(port_spec=spec)

    def test_rejects_an_over_long_spec(self) -> None:
        with pytest.raises(ValidationError, match="characters"):
            CustomScanOptions(port_spec="1-2," * 300)

    def test_version_intensity_is_bounded(self) -> None:
        with pytest.raises(ValidationError):
            CustomScanOptions(version_intensity=11)

    def test_unknown_options_are_rejected(self) -> None:
        """extra='forbid' stops an attacker smuggling raw nmap flags."""
        with pytest.raises(ValidationError):
            CustomScanOptions(raw_arguments="-D RND:10")  # type: ignore[call-arg]

    def test_evasion_timing_templates_are_not_offered(self) -> None:
        """T0/T1 exist to evade IDS and are deliberately absent."""
        assert {template.value for template in TimingTemplate} == {"T2", "T3", "T4"}


class TestForbiddenArgumentsNeverAppear:
    """No reachable option combination may produce an evasion or attack flag."""

    def _every_option_set(self):
        for technique in ScanTechnique:
            for selection in PortSelection:
                yield CustomScanOptions(
                    technique=technique,
                    port_selection=selection,
                    port_spec="1-1024" if selection is PortSelection.CUSTOM else None,
                    service_detection=True,
                    os_detection=True,
                    safe_scripts=True,
                    skip_host_discovery=True,
                    traceroute=True,
                )

    @pytest.mark.parametrize("privileged", [False, True])
    def test_no_forbidden_flag_is_reachable(
        self, target, privileged: bool, restore_settings: None
    ) -> None:
        settings.enable_privileged_scans = privileged

        for profile in (ScanProfile.QUICK, ScanProfile.SERVICE, ScanProfile.FULL_TCP):
            args = build_arguments(target, profile)
            assert not set(args) & FORBIDDEN_ARGUMENTS

        for options in self._every_option_set():
            args = build_arguments(target, ScanProfile.CUSTOM, options)
            assert not set(args) & FORBIDDEN_ARGUMENTS

    def test_denylist_covers_the_classic_evasion_flags(self) -> None:
        for flag in ("-D", "-S", "--spoof-mac", "-f", "--mtu", "--data-length", "-T0", "-T1"):
            assert flag in FORBIDDEN_ARGUMENTS


class TestDescribeCommand:
    def test_renders_a_quoted_command_string(self, target) -> None:
        args = build_arguments(target, ScanProfile.QUICK)
        rendered = describe_command("/usr/bin/nmap", args)
        assert rendered.startswith("/usr/bin/nmap")
        assert rendered.endswith("10.0.0.5")
