import ipaddress
import socket
from urllib.parse import urlparse

from .exceptions import UnsafeURLError

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain"}


def _is_blocked_ip(ip: str) -> bool:
    address = ipaddress.ip_address(ip)
    return (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    )


def validate_public_url(url: str) -> str:
    parsed = urlparse((url or "").strip())
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError("Solo se permiten URLs HTTP o HTTPS.")
    if not parsed.hostname:
        raise UnsafeURLError("La URL no contiene un host válido.")
    if parsed.username or parsed.password:
        raise UnsafeURLError("No se permiten credenciales embebidas en la URL.")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local"):
        raise UnsafeURLError("No se permiten hosts locales.")

    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        try:
            infos = socket.getaddrinfo(hostname, None)
        except socket.gaierror as exc:
            raise UnsafeURLError("No se pudo resolver el host de la URL.") from exc
        if not infos:
            raise UnsafeURLError("No se pudo resolver el host de la URL.")
        for info in infos:
            resolved_ip = info[4][0]
            if _is_blocked_ip(resolved_ip):
                raise UnsafeURLError("No se permiten destinos privados o locales.")
    else:
        if _is_blocked_ip(str(ip)):
            raise UnsafeURLError("No se permiten destinos privados o locales.")

    return parsed.geturl()
