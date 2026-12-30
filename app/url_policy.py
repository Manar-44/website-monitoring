import os
import socket
import ipaddress

from urllib.parse import urlsplit


def validate_target(url):
    target = urlsplit(url)

    allowed_hosts = os.getenv(
        "MONITOR_ALLOWED_HOSTS", "example.com"
    )

    allowed_hosts = [
        host.strip().lower()
        for host in allowed_hosts.split(",")
    ]

    if target.scheme not in ["http", "https"]:
        raise ValueError("Invalid protocol")

    if target.username or target.password:
        raise ValueError("Credentials are not allowed")

    if target.hostname not in allowed_hosts:
        raise ValueError("Website is not approved")

    if target.scheme == "https":
        expected_port = 443
    else:
        expected_port = 80

    if target.port not in [None, expected_port]:
        raise ValueError("Port is not allowed")


def validate_public_dns(url):
    hostname = urlsplit(url).hostname

    addresses = socket.getaddrinfo(
        hostname, None, type=socket.SOCK_STREAM
    )

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global or ip.is_multicast:
            raise ValueError("Non-public address is not allowed")