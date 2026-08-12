"""Scan profiles and nmap argument construction.

Arguments are *built*, never *parsed from user text*. The user picks a profile
and, for the custom profile, a set of typed options drawn from closed
enumerations. Every flag nmap receives originates from a literal in this file.

Deliberately not offered
------------------------
NetScope is a reconnaissance tool. Options whose purpose is to evade detection,
forge traffic, or attack a host are not exposed and are additionally blocked by
:data:`FORBIDDEN_ARGUMENTS` as a defence-in-depth assertion:

* ``-D`` / ``-S`` / ``--spoof-mac`` / ``--source-port`` — source forgery
* ``-f`` / ``--mtu`` / ``--data-length`` / ``--badsum`` — firewall/IDS evasion
* ``-T0`` / ``-T1`` — timing templates whose sole purpose is evading detection
* ``--script`` with ``exploit``/``vuln``/``brute``/``dos`` categories — attack
* ``--iflist`` / ``-oN``-to-arbitrary-paths and other filesystem writes
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import settings
from app.models import ScanProfile
from app.scanner.targets import ValidatedTarget

#: Length is the outer guard against absurd input; the entry count is the limit
#: users actually meet. 64 entries of five digits plus separators needs ~380
#: characters, so the length cap must sit above that or it masks the real rule.
MAX_PORT_SPEC_LENGTH = 512
MAX_PORT_SPEC_ENTRIES = 64


class PortSelection(str, Enum):
    TOP_100 = "top_100"
    TOP_1000 = "top_1000"
    ALL = "all"
    CUSTOM = "custom"


class TimingTemplate(str, Enum):
    """Only polite→aggressive. T0/T1 exist solely to evade IDS and are omitted."""

    POLITE = "T2"
    NORMAL = "T3"
    AGGRESSIVE = "T4"


class ScanTechnique(str, Enum):
    TCP_CONNECT = "tcp_connect"
    TCP_SYN = "tcp_syn"
    UDP = "udp"


#: Any of these appearing in a built argv is a bug — the builder asserts on it.
FORBIDDEN_ARGUMENTS: frozenset[str] = frozenset(
    {
        "-D",
        "-S",
        "--spoof-mac",
        "--source-port",
        "-g",
        "-f",
        "--mtu",
        "--data-length",
        "--badsum",
        "--ip-options",
        "--proxies",
        "-T0",
        "-T1",
        "--script-args",
        "--script-args-file",
        "--datadir",
        "-iL",
        "-oN",
        "-oG",
        "-oA",
        "-oS",
        "--resume",
        "--interactive",
    }
)

#: NSE categories that perform attacks rather than reconnaissance.
FORBIDDEN_SCRIPT_CATEGORIES: frozenset[str] = frozenset(
    {"exploit", "vuln", "brute", "dos", "intrusive", "malware"}
)


class CustomScanOptions(BaseModel):
    """Typed, closed set of controls for the ``custom`` profile."""

    model_config = ConfigDict(extra="forbid")

    port_selection: PortSelection = PortSelection.TOP_1000
    #: Only read when ``port_selection`` is ``custom``. Format: "22,80,443,8000-8100".
    port_spec: str | None = None
    timing: TimingTemplate = TimingTemplate.NORMAL
    technique: ScanTechnique = ScanTechnique.TCP_CONNECT
    service_detection: bool = True
    version_intensity: int = Field(default=5, ge=0, le=9)
    os_detection: bool = False
    #: Runs `--script=safe`, the NSE category explicitly documented as
    #: non-intrusive. Attack categories are never reachable from the API.
    safe_scripts: bool = False
    #: -Pn. Legitimately required on lab networks that drop ICMP.
    skip_host_discovery: bool = False
    traceroute: bool = False

    @field_validator("port_spec")
    @classmethod
    def _validate_port_spec(cls, value: str | None) -> str | None:
        if value is None:
            return None
        spec = value.strip()
        if not spec:
            return None
        if len(spec) > MAX_PORT_SPEC_LENGTH:
            raise ValueError(
                f"Port specification must be under {MAX_PORT_SPEC_LENGTH} characters."
            )

        entries = spec.split(",")
        if len(entries) > MAX_PORT_SPEC_ENTRIES:
            raise ValueError(f"At most {MAX_PORT_SPEC_ENTRIES} port entries are allowed.")

        for entry in entries:
            item = entry.strip()
            if not item:
                raise ValueError("Port specification contains an empty entry.")
            if "-" in item:
                bounds = item.split("-")
                if len(bounds) != 2:
                    raise ValueError(f"Invalid port range: {item!r}")
                low, high = (_parse_port(part, item) for part in bounds)
                if low > high:
                    raise ValueError(f"Port range is inverted: {item!r}")
            else:
                _parse_port(item, item)

        return ",".join(entry.strip() for entry in entries)


def _parse_port(raw: str, context: str) -> int:
    value = raw.strip()
    if not value.isdigit():
        raise ValueError(f"Invalid port value in {context!r}: {raw!r}")
    port = int(value)
    if not 1 <= port <= 65535:
        raise ValueError(f"Port out of range in {context!r}: {port}")
    return port


@dataclass(frozen=True, slots=True)
class ProfileSpec:
    """Static description of a built-in profile, for the API and the UI."""

    key: ScanProfile
    label: str
    description: str
    #: Roughly how long this profile takes, shown in the UI.
    estimated_duration: str
    #: Flags applied on top of the common base arguments.
    arguments: tuple[str, ...] = field(default=())
    #: Flags dropped when the process lacks raw-socket privileges.
    privileged_arguments: tuple[str, ...] = field(default=())


PROFILE_SPECS: dict[ScanProfile, ProfileSpec] = {
    ScanProfile.QUICK: ProfileSpec(
        key=ScanProfile.QUICK,
        label="Quick Scan",
        description=(
            "Fast sweep of the 100 most common TCP ports. Best first look at an "
            "unfamiliar host or range."
        ),
        estimated_duration="Seconds to ~1 minute",
        arguments=("-T4", "-F"),
    ),
    ScanProfile.SERVICE: ProfileSpec(
        key=ScanProfile.SERVICE,
        label="Service Scan",
        description=(
            "Top 1000 TCP ports with service and version detection, so you learn "
            "what is actually listening rather than just which ports are open."
        ),
        estimated_duration="1–5 minutes",
        arguments=("-T4", "--top-ports", "1000", "-sV", "--version-intensity", "5"),
    ),
    ScanProfile.FULL_TCP: ProfileSpec(
        key=ScanProfile.FULL_TCP,
        label="Full TCP Scan",
        description=(
            "All 65,535 TCP ports with version detection. Thorough and slow — use "
            "it when you need certainty that nothing was missed."
        ),
        estimated_duration="10–60 minutes per host",
        arguments=("-T4", "-p-", "-sV", "--version-intensity", "5"),
    ),
    ScanProfile.CUSTOM: ProfileSpec(
        key=ScanProfile.CUSTOM,
        label="Custom",
        description=(
            "Choose port range, timing, technique and detection options from a "
            "vetted set of controls."
        ),
        estimated_duration="Varies with the options chosen",
    ),
}


class ArgumentBuildError(ValueError):
    """Raised when a requested option set cannot be turned into a safe argv."""


def _base_arguments() -> list[str]:
    """Arguments applied to every scan regardless of profile."""
    return [
        "-oX",
        "-",  # XML to stdout: parsed structurally, never scraped from text
        "--host-timeout",
        f"{settings.host_timeout_seconds}s",
        "--max-retries",
        "2",
        "--webxml",  # emit the stylesheet reference only; no local file writes
    ]


def _custom_arguments(options: CustomScanOptions) -> list[str]:
    args: list[str] = [f"-{options.timing.value}"]

    if options.technique is ScanTechnique.TCP_SYN and settings.enable_privileged_scans:
        args.append("-sS")
    elif options.technique is ScanTechnique.UDP and settings.enable_privileged_scans:
        args.extend(["-sU", "--top-ports", "50"])
    else:
        # Unprivileged fallback. -sT works as any user; a requested SYN or UDP
        # scan is downgraded rather than producing a run nmap would refuse.
        args.append("-sT")

    if options.technique is not ScanTechnique.UDP:
        if options.port_selection is PortSelection.TOP_100:
            args.append("-F")
        elif options.port_selection is PortSelection.TOP_1000:
            args.extend(["--top-ports", "1000"])
        elif options.port_selection is PortSelection.ALL:
            args.append("-p-")
        elif options.port_selection is PortSelection.CUSTOM:
            if not options.port_spec:
                raise ArgumentBuildError(
                    "A port specification is required when port selection is 'custom'."
                )
            args.extend(["-p", options.port_spec])

    if options.service_detection:
        args.extend(["-sV", "--version-intensity", str(options.version_intensity)])

    if options.os_detection and settings.enable_privileged_scans:
        args.append("-O")

    if options.safe_scripts:
        args.append("--script=safe")

    if options.skip_host_discovery:
        args.append("-Pn")

    if options.traceroute and settings.enable_privileged_scans:
        args.append("--traceroute")

    return args


def _assert_safe(args: list[str]) -> None:
    """Final gate: no forbidden flag may reach the subprocess."""
    for arg in args:
        flag = arg.split("=", 1)[0]
        if flag in FORBIDDEN_ARGUMENTS:
            raise ArgumentBuildError(f"Refusing to build a scan containing {flag!r}.")
        if flag == "--script":
            value = arg.split("=", 1)[1] if "=" in arg else ""
            requested = {part.strip().lower() for part in value.split(",")}
            blocked = requested & FORBIDDEN_SCRIPT_CATEGORIES
            if blocked:
                raise ArgumentBuildError(
                    f"NSE category not permitted: {', '.join(sorted(blocked))}."
                )


def build_arguments(
    target: ValidatedTarget,
    profile: ScanProfile,
    custom_options: CustomScanOptions | None = None,
) -> list[str]:
    """Build the full nmap argument list for a scan.

    The target is appended last and is always a single element, so it cannot be
    reinterpreted as a flag.

    Args:
        target: Output of :func:`app.scanner.targets.validate_target`.
        profile: Which profile to run.
        custom_options: Required when ``profile`` is ``CUSTOM``, ignored otherwise.

    Returns:
        Argument list *excluding* the executable path.
    """
    spec = PROFILE_SPECS.get(profile)
    if spec is None:  # pragma: no cover - enum exhausted
        raise ArgumentBuildError(f"Unknown scan profile: {profile}")

    args = _base_arguments()

    if profile is ScanProfile.CUSTOM:
        options = custom_options or CustomScanOptions()
        args.extend(_custom_arguments(options))
    else:
        args.extend(spec.arguments)
        if settings.enable_privileged_scans:
            args.extend(spec.privileged_arguments)
        else:
            # Without raw sockets nmap cannot SYN scan; be explicit about connect().
            args.append("-sT")

    if target.kind.value == "ipv6":
        args.append("-6")

    _assert_safe(args)

    args.append(target.normalized)
    return args


def describe_command(executable: str, args: list[str]) -> str:
    """Render an argv as a copy-pasteable command string for display only.

    This output is never executed; it exists so the UI can show what ran.
    """
    return shlex.join([executable, *args])


def list_profiles() -> list[ProfileSpec]:
    return list(PROFILE_SPECS.values())
