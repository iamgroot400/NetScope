"""Scan target validation.

This module is the single gate between user input and the nmap argv. Nothing
reaches the subprocess without passing through :func:`validate_target`.

Two independent layers protect the boundary:

1. **Structural validation** — the input must parse as an IPv4/IPv6 address, a
   CIDR network, or an RFC 1123 hostname. Anything else is rejected outright,
   so there is no code path where an arbitrary string becomes an argument.
2. **Policy validation** — even a well-formed target is refused if it exceeds
   the configured CIDR size, falls outside an operator-defined allowlist, or
   points at address space that must never be scanned (multicast, broadcast,
   reserved).

Command injection is structurally impossible here because the runner uses
``asyncio.create_subprocess_exec`` with an argument list and never a shell.
The character denylist below is defence in depth, not the primary control.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from enum import Enum

from app.config import settings

#: Characters that carry meaning to a shell. None of them can appear in a valid
#: IP, CIDR or hostname, so their presence signals a malformed or hostile input.
SHELL_METACHARACTERS = set(";|&$`><\\!*?()[]{}'\"\n\r\t ")

#: RFC 1123 hostname: labels of alphanumerics and hyphens, dot separated.
HOSTNAME_PATTERN = re.compile(
    r"^(?=.{1,253}$)"
    r"(?!-)[A-Za-z0-9-]{1,63}(?<!-)"
    r"(?:\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*\.?$"
)

MAX_TARGET_LENGTH = 255


class TargetKind(str, Enum):
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    CIDR = "cidr"
    HOSTNAME = "hostname"


class TargetValidationError(ValueError):
    """Raised when a target is malformed or disallowed by policy."""


@dataclass(frozen=True, slots=True)
class ValidatedTarget:
    """A target that has passed every check and is safe to pass to nmap."""

    raw: str
    normalized: str
    kind: TargetKind
    #: Number of addresses the target covers (1 for a single host; unknown
    #: hostnames also count as 1 since they resolve to a single scan unit).
    address_count: int

    @property
    def is_network(self) -> bool:
        return self.kind is TargetKind.CIDR


def _reject_metacharacters(value: str) -> None:
    offending = sorted(set(value) & SHELL_METACHARACTERS)
    if offending:
        raise TargetValidationError(
            f"Target contains disallowed characters: {''.join(offending)!r}"
        )


def _check_address_policy(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    """Reject address space that is never a legitimate scan target."""
    if address.is_multicast:
        raise TargetValidationError("Multicast addresses cannot be scanned.")
    if address.is_unspecified:
        raise TargetValidationError("The unspecified address cannot be scanned.")
    if address.is_reserved:
        raise TargetValidationError("Reserved address space cannot be scanned.")
    if isinstance(address, ipaddress.IPv4Address) and str(address) == "255.255.255.255":
        raise TargetValidationError("The broadcast address cannot be scanned.")

    if not settings.allow_public_targets and address.is_global:
        raise TargetValidationError(
            "This instance is restricted to private/lab networks; "
            "public addresses are not permitted."
        )


def _check_allowlist(
    network: ipaddress.IPv4Network | ipaddress.IPv6Network,
) -> None:
    """Enforce NETSCOPE_ALLOWED_TARGET_NETWORKS when the operator has set it."""
    if not settings.allowed_target_networks:
        return

    for entry in settings.allowed_target_networks:
        try:
            allowed = ipaddress.ip_network(entry, strict=False)
        except ValueError:  # pragma: no cover - misconfiguration
            continue
        if allowed.version != network.version:
            continue
        if network.subnet_of(allowed):  # type: ignore[arg-type]
            return

    raise TargetValidationError(
        "Target is outside the networks this instance is permitted to scan "
        f"({', '.join(settings.allowed_target_networks)})."
    )


def _validate_ip(value: str) -> ValidatedTarget:
    address = ipaddress.ip_address(value)
    _check_address_policy(address)
    _check_allowlist(ipaddress.ip_network(address))
    return ValidatedTarget(
        raw=value,
        normalized=str(address),
        kind=TargetKind.IPV6 if address.version == 6 else TargetKind.IPV4,
        address_count=1,
    )


def _validate_cidr(value: str) -> ValidatedTarget:
    try:
        network = ipaddress.ip_network(value, strict=False)
    except ValueError as exc:
        raise TargetValidationError(f"Invalid CIDR range: {exc}") from exc

    if network.num_addresses > settings.max_cidr_hosts:
        raise TargetValidationError(
            f"Range covers {network.num_addresses} addresses, which exceeds the "
            f"configured limit of {settings.max_cidr_hosts}. Scan a smaller prefix."
        )

    _check_address_policy(network.network_address)
    _check_allowlist(network)

    return ValidatedTarget(
        raw=value,
        normalized=str(network),
        kind=TargetKind.CIDR,
        address_count=network.num_addresses,
    )


def _validate_hostname(value: str) -> ValidatedTarget:
    if not HOSTNAME_PATTERN.match(value):
        raise TargetValidationError(
            "Target is not a valid IP address, CIDR range, or hostname."
        )

    # A name whose final label is all digits (e.g. "999.999.999.999" or
    # "10.0.0.256") is a malformed IP address, not a hostname someone meant to
    # resolve — RFC 1123 §2.1 requires the top-level label to be alphabetic.
    # Saying so here beats letting nmap fail with "Failed to resolve".
    if value.rstrip(".").rsplit(".", 1)[-1].isdigit():
        raise TargetValidationError(
            f"{value!r} is not a valid IP address. Check for a typo, or use a "
            "hostname whose top-level domain is alphabetic."
        )

    if settings.allowed_target_networks:
        # A hostname cannot be checked against the allowlist without resolving
        # it, and resolution is attacker-influenced. Refuse rather than guess.
        raise TargetValidationError(
            "This instance restricts scanning to specific networks; "
            "supply an IP address or CIDR range instead of a hostname."
        )
    return ValidatedTarget(
        raw=value,
        normalized=value.rstrip("."),
        kind=TargetKind.HOSTNAME,
        address_count=1,
    )


def validate_target(raw_target: str) -> ValidatedTarget:
    """Validate and normalize a scan target.

    Args:
        raw_target: Untrusted string from the API request.

    Returns:
        A :class:`ValidatedTarget` safe to place in an nmap argument list.

    Raises:
        TargetValidationError: If the target is malformed or policy-blocked.
    """
    if not isinstance(raw_target, str):
        raise TargetValidationError("Target must be a string.")

    value = raw_target.strip()
    if not value:
        raise TargetValidationError("Target must not be empty.")
    if len(value) > MAX_TARGET_LENGTH:
        raise TargetValidationError(f"Target must be at most {MAX_TARGET_LENGTH} characters.")

    _reject_metacharacters(value)

    # A leading hyphen would be read by nmap as an option rather than a target.
    if value.startswith("-"):
        raise TargetValidationError("Target must not begin with '-'.")

    if "/" in value:
        return _validate_cidr(value)

    try:
        return _validate_ip(value)
    except TargetValidationError:
        raise
    except ValueError:
        pass  # not an IP literal — fall through to hostname handling

    return _validate_hostname(value)
