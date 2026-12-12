"""Which URLs a webhook may be sent to, so a webhook can't reach our own network.

Pure and offline: no DNS. Registration checks a URL here; the worker checks it again before
each send and also checks every address the host resolves to (`is_public_address`), since a
public name can point at a private address.

A host listed in `allowed_hosts` (exact `host:port`, from `WEBHOOK_ALLOWED_HOSTS`) skips every
rule but the scheme, so a demo can reach a receiver on the internal network.
"""

import socket
from collections.abc import Collection
from ipaddress import IPv4Address, IPv6Address, ip_address
from urllib.parse import SplitResult, urlsplit

type IPAddress = IPv4Address | IPv6Address

INVALID = "URL is not valid."
NOT_HTTPS = "URL must use https."
NOT_443 = "URL must use port 443."
HAS_USERINFO = "URL must not contain a username or password."
LOCALHOST = "URL must not point to localhost."
NOT_PUBLIC = "URL must not point to a private or reserved address."

WEB_SCHEMES = ("http", "https")
DEFAULT_PORTS = {"http": 80, "https": 443}


def is_public_address(ip: IPAddress) -> bool:
    """Whether `ip` is a public internet address: not loopback, private, link-local (cloud
    metadata), reserved, multicast or any other special range. An IPv4 address written as
    IPv6 (`::ffff:127.0.0.1`) is judged as the IPv4 address it is."""
    if isinstance(ip, IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    # `is_global` counts multicast as global; a webhook never goes to a multicast group.
    return ip.is_global and not ip.is_multicast


def parse_ip_literal(host: str) -> IPAddress | None:
    """The address `host` spells, in any form a resolver would accept (`127.0.0.1`, `127.1`,
    `2130706433`, `0x7f.1`, `::1`), or None for a host name."""
    try:
        return ip_address(host)
    except ValueError:
        pass
    try:
        return IPv4Address(socket.inet_aton(host))
    except OSError:
        return None


def _split(url: str) -> SplitResult | None:
    """The URL's parts with a usable host and port, or None if it has neither."""
    try:
        parts = urlsplit(url.strip())
        parts.port  # noqa: B018 - raises ValueError for a port that isn't a number in range
    except ValueError:
        return None
    if not parts.hostname:
        return None
    return parts


def _normal_host(parts: SplitResult) -> str:
    """The host, lowercased, without a trailing dot (`Example.COM.` is `example.com`)."""
    assert parts.hostname is not None
    return parts.hostname.rstrip(".")


def _host_port(parts: SplitResult) -> str:
    host = _normal_host(parts)
    if ":" in host:
        host = f"[{host}]"
    port = parts.port or DEFAULT_PORTS.get(parts.scheme.lower())
    return f"{host}:{port}"


def host_port(url: str) -> str:
    """`host:port` of the URL, as `WEBHOOK_ALLOWED_HOSTS` lists it: the host lowercased, no
    trailing dot, IPv6 in brackets, and the scheme's default port when none is given."""
    parts = _split(url)
    if parts is None:
        raise ValueError(INVALID)
    return _host_port(parts)


def is_allowlisted(url: str, allowed_hosts: Collection[str]) -> bool:
    """Whether the URL's `host:port` is one the settings let through every address rule."""
    parts = _split(url)
    return parts is not None and _host_port(parts) in allowed_hosts


def _scheme(url: str) -> str:
    """The URL's scheme, lowercased; empty when it has none or can't be parsed."""
    if "://" not in url:
        return ""
    try:
        return urlsplit(url.strip()).scheme.lower()
    except ValueError:
        return ""


def _is_localhost_name(host: str) -> bool:
    return host == "localhost" or host.endswith(".localhost")


def check_url(url: str, allowed_hosts: Collection[str]) -> str | None:
    """Why the URL may not receive webhooks, or None when it may.

    Only `https` on port 443, with no username or password, to a host that is not a localhost
    name and, when it is an IP address, a public one. An allowlisted `host:port` may also use
    `http` and any port. Host names are not resolved here.
    """
    scheme = _scheme(url)
    parts = _split(url)
    if not scheme:
        return INVALID
    if scheme not in WEB_SCHEMES:
        return NOT_HTTPS
    if parts is None:
        return INVALID
    if _host_port(parts) in allowed_hosts:
        return None
    if scheme != "https":
        return NOT_HTTPS
    if parts.username is not None or parts.password is not None:
        return HAS_USERINFO
    if (parts.port or 443) != 443:
        return NOT_443
    host = _normal_host(parts)
    if _is_localhost_name(host):
        return LOCALHOST
    ip = parse_ip_literal(host)
    if ip is not None and not is_public_address(ip):
        return NOT_PUBLIC
    return None
