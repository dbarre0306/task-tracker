from ipaddress import ip_address

import pytest

from app.modules.webhooks.domain.url_policy import (
    check_url,
    host_port,
    is_allowlisted,
    is_public_address,
    parse_ip_literal,
)

PRIVATE = "URL must not point to a private or reserved address."


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "127.255.255.254",
        "::1",
        "10.1.2.3",
        "172.16.0.1",
        "172.31.255.255",
        "192.168.1.1",
        "fc00::1",
        "fd12::1",
        "169.254.169.254",
        "fe80::1",
        "0.0.0.0",
        "224.0.0.1",
        "239.255.255.250",
        "ff02::1",
        "ff0e::1",
        "240.0.0.1",
        "255.255.255.255",
        "100.64.0.1",
        "::ffff:127.0.0.1",
        "::ffff:10.0.0.1",
    ],
)
def test_non_public_addresses(ip: str) -> None:
    assert is_public_address(ip_address(ip)) is False


@pytest.mark.parametrize("ip", ["93.184.215.14", "2606:4700::1111", "::ffff:93.184.215.14"])
def test_public_addresses(ip: str) -> None:
    assert is_public_address(ip_address(ip)) is True


@pytest.mark.parametrize(
    ("host", "ip"),
    [
        ("10.0.0.1", "10.0.0.1"),
        ("2130706433", "127.0.0.1"),
        ("0x7f.1", "127.0.0.1"),
        ("127.1", "127.0.0.1"),
        ("::1", "::1"),
    ],
)
def test_ip_literals_in_any_form_are_parsed(host: str, ip: str) -> None:
    assert parse_ip_literal(host) == ip_address(ip)


@pytest.mark.parametrize("host", ["example.com", "webhook-receiver", "deadbeef"])
def test_host_names_are_not_ip_literals(host: str) -> None:
    assert parse_ip_literal(host) is None


@pytest.mark.parametrize(
    ("url", "reason"),
    [
        ("ftp://example.com/x", "URL must use https."),
        ("http://example.com/x", "URL must use https."),
        ("gopher://example.com/x", "URL must use https."),
        ("file:///etc/passwd", "URL must use https."),
        ("https://example.com:8443/x", "URL must use port 443."),
        ("https://example.com:80/x", "URL must use port 443."),
        ("https://u:p@example.com/x", "URL must not contain a username or password."),
        ("https://u@example.com/x", "URL must not contain a username or password."),
        ("https://localhost/x", "URL must not point to localhost."),
        ("https://LOCALHOST./x", "URL must not point to localhost."),
        ("https://api.localhost/x", "URL must not point to localhost."),
        ("https://10.0.0.1/x", PRIVATE),
        ("https://127.0.0.1/x", PRIVATE),
        ("https://2130706433/x", PRIVATE),
        ("https://0x7f.1/x", PRIVATE),
        ("https://[::1]/x", PRIVATE),
        ("https://[::ffff:127.0.0.1]/x", PRIVATE),
        ("https://169.254.169.254/latest", PRIVATE),
        ("not a url", "URL is not valid."),
        ("https:///x", "URL is not valid."),
        ("https://example.com:99999/x", "URL is not valid."),
        ("https://example.com:abc/x", "URL is not valid."),
        ("https://[::1/x", "URL is not valid."),
    ],
)
def test_rejected(url: str, reason: str) -> None:
    assert check_url(url, []) == reason


def test_public_https_is_allowed() -> None:
    assert check_url("https://hooks.example.com/a?b=c", []) is None


def test_explicit_443_is_allowed() -> None:
    assert check_url("https://hooks.example.com:443/a", []) is None


def test_public_ip_literal_is_allowed() -> None:
    assert check_url("https://93.184.215.14/a", []) is None


def test_allowlisted_host_may_use_http_and_its_port() -> None:
    assert check_url("http://webhook-receiver:8080/hook", ["webhook-receiver:8080"]) is None


def test_allowlist_matches_ignoring_case_and_a_trailing_dot() -> None:
    assert check_url("http://Webhook-Receiver.:8080/hook", ["webhook-receiver:8080"]) is None


def test_allowlist_is_exact_host_and_port() -> None:
    assert check_url("http://webhook-receiver:9090/hook", ["webhook-receiver:8080"]) is not None


def test_allowlisted_localhost_is_allowed_only_when_listed() -> None:
    assert check_url("http://localhost:9000/h", ["webhook-receiver:8080"]) is not None
    assert check_url("http://localhost:9000/h", ["localhost:9000"]) is None


def test_allowlist_still_rejects_other_schemes() -> None:
    assert check_url("ftp://webhook-receiver:8080/h", ["webhook-receiver:8080"]) == (
        "URL must use https."
    )


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://Webhook-Receiver.:8080/", "webhook-receiver:8080"),
        ("https://Example.com/x", "example.com:443"),
        ("http://example.com/x", "example.com:80"),
        ("https://[::1]:8443/x", "[::1]:8443"),
    ],
)
def test_host_port_normalizes(url: str, expected: str) -> None:
    assert host_port(url) == expected


def test_is_allowlisted() -> None:
    assert is_allowlisted("http://webhook-receiver:8080/h", ["webhook-receiver:8080"]) is True
    assert is_allowlisted("https://example.com/h", ["webhook-receiver:8080"]) is False
    assert is_allowlisted("not a url", ["webhook-receiver:8080"]) is False
