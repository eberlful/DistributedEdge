"""Authenticated, bounded JSON RPC between configured DistributedEdge peers."""

import hashlib
import hmac
import http.client
import json
import math
import socket
import ssl
import threading
import time
from urllib.parse import urlsplit

_JOB_KEYS = ("owner", "id", "profile", "priority", "deadline", "image")
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_REJECTION_CODES = {
    "invalid_input",
    "unavailable",
    "overloaded",
    "deadline",
    "conflict",
    "clock",
}
_ERROR_CODES = _REJECTION_CODES | {"technical", "unauthorized", "forbidden"}


class PeerError(Exception):
    def __init__(self, code: str, message: str, ambiguous: bool = False):
        super().__init__(message)
        self.code = code
        self.ambiguous = ambiguous


def _fingerprint(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("peer fingerprint must be SHA-256 hexadecimal")
    value = value.strip().replace(":", "").lower()
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("peer fingerprint must be SHA-256 hexadecimal")
    return value


def _peer_url(value: str) -> tuple[str, int]:
    if not isinstance(value, str):
        raise ValueError("peer URL must be a fixed HTTPS origin")
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.path not in ("", "/")
        or url.query
        or url.fragment
    ):
        raise ValueError("peer URL must be a fixed HTTPS origin")
    port = url.port if url.port is not None else 443
    if not 1 <= port <= 65535:
        raise ValueError("peer port must be positive")
    return url.hostname, port


def _peer_pins(config):
    pins = {}
    seen = set()
    for peer_id, peer in config.get("peers", {}).items():
        fingerprint = _fingerprint(peer["fingerprint"])
        if fingerprint in seen:
            raise ValueError("a peer certificate must map to exactly one IPC")
        seen.add(fingerprint)
        pins[peer_id] = fingerprint
    return pins


def tls_server(config: dict) -> ssl.SSLContext:
    """Permit app clients without a certificate; peer routes still need one."""
    _peer_pins(config)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(config["cert"], config["key"])
    context.load_verify_locations(cafile=config["ca"])
    context.verify_mode = ssl.CERT_OPTIONAL
    return context


def peer_identity(connection, config: dict) -> str | None:
    """Map a TLS-verified leaf to the explicit allowlist, never to its CN."""
    if not hasattr(connection, "getpeercert"):
        return None
    try:
        leaf = connection.getpeercert(binary_form=True)
    except (OSError, ValueError):
        return None
    if not leaf:
        return None
    fingerprint = hashlib.sha256(leaf).hexdigest()
    for peer_id, expected in _peer_pins(config).items():
        if hmac.compare_digest(fingerprint, expected):
            return peer_id
    return None


def _shutdown(sock) -> None:
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


class PeerClient:
    def __init__(self, config: dict):
        self._peers = {
            peer_id: (*_peer_url(config["peers"][peer_id]["url"]), fingerprint)
            for peer_id, fingerprint in _peer_pins(config).items()
        }
        ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=config["ca"])
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(config["cert"], config["key"])
        self._context = ctx

    def get_profiles(self, peer_id: str, timeout: float) -> dict:
        return self._request(peer_id, "GET", "/internal/v1/profiles", None, timeout)

    def execute(self, peer_id: str, job: dict, timeout: float) -> dict:
        try:
            # Do not forward application credentials, results, or store metadata.
            body = json.dumps(
                {key: job[key] for key in _JOB_KEYS}, allow_nan=False
            ).encode()
        except (KeyError, TypeError, ValueError):
            raise PeerError("invalid_input", "invalid execution request") from None
        return self._request(peer_id, "POST", "/internal/v1/execute", body, timeout)

    def _request(self, peer_id, method, path, body, timeout):
        target = self._peers.get(peer_id)
        if target is None:
            raise PeerError("unavailable", "IPC is not in the allowlist")
        if not math.isfinite(timeout) or timeout <= 0:
            raise PeerError("deadline", "no time left for peer request")
        host, port, expected = target
        deadline = time.monotonic() + timeout
        connection = http.client.HTTPSConnection(
            host, port, timeout=timeout, context=self._context
        )
        timer = None
        sent = False
        executing = method == "POST"
        try:
            connection.connect()
            sock = connection.sock
            leaf = sock.getpeercert(binary_form=True)
            if not leaf or not hmac.compare_digest(
                hashlib.sha256(leaf).hexdigest(), expected
            ):
                raise PeerError("unavailable", "peer certificate pin mismatch")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PeerError("deadline", "peer connection exhausted request time")
            sock.settimeout(remaining)
            # Socket timeouts alone reset after each read; the timer also stops
            # peers that trickle headers/download chunks beyond our deadline.
            timer = threading.Timer(remaining, _shutdown, (sock,))
            timer.daemon = True
            timer.start()
            headers = {"Accept": "application/json", "Connection": "close"}
            if body is not None:
                headers["Content-Type"] = "application/json"
            sent = True  # A partial upload or lost reply can represent acceptance.
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            raw = response.read(_MAX_RESPONSE_BYTES + 1)
            if response.length not in (0, None) or len(raw) > _MAX_RESPONSE_BYTES:
                raise PeerError("technical", "invalid peer response length", executing)
            if time.monotonic() >= deadline:
                raise PeerError(
                    "deadline", "peer reply exceeded request deadline", executing
                )
            try:
                payload = json.loads(raw)
                if not isinstance(payload, dict):
                    raise ValueError("expected object")
            except (UnicodeError, ValueError, RecursionError):
                raise PeerError(
                    "technical", "invalid JSON reply from peer", executing
                ) from None
            if not 200 <= response.status < 300:
                code = payload.get("error")
                if not isinstance(code, str) or code not in _ERROR_CODES:
                    code = "technical"
                raise PeerError(
                    code,
                    "peer rejected request",
                    executing and code not in _REJECTION_CODES,
                )
            return payload
        except (OSError, http.client.HTTPException):
            raise PeerError(
                "technical" if sent else "unavailable",
                "peer connection failed",
                ambiguous=sent and executing,
            ) from None
        finally:
            if timer is not None:
                timer.cancel()
            connection.close()
