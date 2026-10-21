"""Protect stored RTSP secrets and restrict destinations to configured camera networks."""

import ipaddress
import os
import socket
from urllib.parse import urlsplit

from cryptography.fernet import Fernet, MultiFernet


def _cipher():
    keys = [
        value.strip()
        for value in os.getenv("CAMERA_ENCRYPTION_KEYS", "").split(",")
        if value.strip()
    ]
    if not keys:
        raise ValueError("CAMERA_ENCRYPTION_KEYS must contain a Fernet key")
    return MultiFernet([Fernet(key.encode()) for key in keys])


def protect_url(value: str) -> str:
    """Encrypt with the first key; remaining keys permit staged key rotation."""
    if not os.getenv("CAMERA_ENCRYPTION_KEYS"):
        if os.getenv("APP_ENV", "development") == "production":
            raise ValueError("Camera encryption is required in production")
        return value
    return "enc:" + _cipher().encrypt(value.encode()).decode()


def reveal_url(value: str) -> str:
    if value.startswith("enc:"):
        return _cipher().decrypt(value[4:].encode()).decode()
    return value


def validate_camera_url(value: str) -> str:
    """Resolve every address and fail closed outside the operator's camera CIDRs.

    An egress firewall must enforce the same networks to prevent DNS rebinding
    and restrict the camera VLAN independently of application validation.
    """
    value = value.strip()
    try:
        parts = urlsplit(value)
        if parts.scheme.lower() != "rtsp" or not parts.hostname or parts.fragment:
            raise ValueError
        port = parts.port or 554
    except ValueError as exc:
        raise ValueError("Provide a valid RTSP URL without a fragment") from exc
    configured = os.getenv("CAMERA_ALLOWED_NETWORKS", "")
    if not configured:
        if os.getenv("APP_ENV", "development") == "production":
            raise ValueError("CAMERA_ALLOWED_NETWORKS must be configured")
        return value
    networks = [
        ipaddress.ip_network(item.strip()) for item in configured.split(",") if item.strip()
    ]
    try:
        addresses = socket.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError("Camera hostname could not be resolved") from exc
    if not addresses or any(
        not any(ipaddress.ip_address(item[4][0]) in net for net in networks) for item in addresses
    ):
        raise ValueError("Camera address is outside CAMERA_ALLOWED_NETWORKS")
    return value
