import hashlib
import io
import json
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from distributededge.transport import PeerClient, PeerError, peer_identity, tls_server


class FakeConnection:
    def __init__(self, leaf):
        self.leaf = leaf

    def getpeercert(self, binary_form=False):
        assert binary_form
        return self.leaf


class IdentityTests(unittest.TestCase):
    def test_exact_leaf_pin_not_an_identity_claim(self):
        pin = hashlib.sha256(b"allowed").hexdigest()
        cfg = {"peers": {"ipc-1": {"fingerprint": pin.upper()}}}
        self.assertEqual(peer_identity(FakeConnection(b"allowed"), cfg), "ipc-1")
        self.assertIsNone(peer_identity(FakeConnection(b"wrong"), cfg))
        self.assertIsNone(peer_identity(FakeConnection(None), cfg))
        self.assertIsNone(peer_identity(object(), cfg))

    def test_duplicate_pins_rejected(self):
        peers = {"a": {"fingerprint": "ab" * 32}, "b": {"fingerprint": "AB" * 32}}
        with self.assertRaisesRegex(ValueError, "exactly one"):
            peer_identity(FakeConnection(b"cert"), {"peers": peers})


@unittest.skipUnless(
    shutil.which("openssl"), "requires openssl for temporary certificates"
)
class PeerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        cls._openssl(
            "req",
            "-x509",
            "-nodes",
            "-newkey",
            "rsa:2048",
            "-keyout",
            "ca.key",
            "-out",
            "ca.crt",
            "-subj",
            "/CN=IPC Test CA",
            "-days",
            "1",
        )
        (cls.root / "leaf.ext").write_text(
            "subjectAltName=DNS:localhost,IP:127.0.0.1\n"
            "extendedKeyUsage=serverAuth,clientAuth\n"
        )
        for name in ("server", "client"):
            cls._openssl(
                "req",
                "-nodes",
                "-newkey",
                "rsa:2048",
                "-keyout",
                f"{name}.key",
                "-out",
                f"{name}.csr",
                "-subj",
                "/CN=localhost",
            )
            cls._openssl(
                "x509",
                "-req",
                "-in",
                f"{name}.csr",
                "-CA",
                "ca.crt",
                "-CAkey",
                "ca.key",
                "-CAcreateserial",
                "-out",
                f"{name}.crt",
                "-extfile",
                "leaf.ext",
                "-days",
                "1",
            )

    @classmethod
    def _openssl(cls, *args):
        subprocess.run(
            ["openssl", *args], cwd=cls.root, capture_output=True, check=True
        )

    @classmethod
    def pin(cls, name):
        pem = (cls.root / f"{name}.crt").read_text()
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()

    @classmethod
    def config(cls, name, peers):
        return dict(
            cert=str(cls.root / f"{name}.crt"),
            key=str(cls.root / f"{name}.key"),
            ca=str(cls.root / "ca.crt"),
            peers=peers,
        )

    def test_contexts_require_tls_and_peer_client_rejects_bad_urls(self):
        context = tls_server(self.config("server", {}))
        self.assertEqual(context.verify_mode, ssl.CERT_OPTIONAL)
        self.assertGreaterEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        for url in (
            "http://localhost",
            "https://a:0",
            "https://user@a",
            "https://a/test",
            "https://a?redirect=x",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                PeerClient(
                    self.config(
                        "client",
                        {
                            "s": {"url": url, "fingerprint": self.pin("server")},
                        },
                    )
                )

    def test_wrong_pin_never_sends_request_even_without_sockets(self):
        peer = PeerClient(
            self.config(
                "client",
                {
                    "s": {"url": "https://localhost", "fingerprint": "aa" * 32},
                },
            )
        )
        with patch("distributededge.transport.http.client.HTTPSConnection") as ctor:
            conn = ctor.return_value
            conn.sock = FakeConnection(b"unexpected leaf")
            with self.assertRaisesRegex(PeerError, "pin mismatch") as exc:
                peer.get_profiles("s", 1)
            self.assertFalse(exc.exception.ambiguous)
            conn.request.assert_not_called()

    def test_malformed_and_oversize_responses_are_ambiguous_for_execution(self):
        peer = PeerClient(
            self.config(
                "client",
                {
                    "s": {
                        "url": "https://localhost",
                        "fingerprint": self.pin("server"),
                    },
                },
            )
        )
        leaf = ssl.PEM_cert_to_DER_cert((self.root / "server.crt").read_text())
        for data in (b"<html>", b" " * (2 * 1024 * 1024 + 1)):
            with self.subTest(length=len(data)):
                with patch(
                    "distributededge.transport.http.client.HTTPSConnection"
                ) as ctor:
                    conn = ctor.return_value
                    conn.sock.getpeercert.return_value = leaf
                    response = conn.getresponse.return_value
                    response.read.side_effect = io.BytesIO(data).read
                    response.length = 0
                    with self.assertRaises(PeerError) as exc:
                        peer.execute(
                            "s",
                            dict.fromkeys(
                                (
                                    "owner",
                                    "id",
                                    "profile",
                                    "priority",
                                    "deadline",
                                    "image",
                                ),
                                "v",
                            ),
                            1,
                        )
                    self.assertTrue(exc.exception.ambiguous)
                    self.assertEqual(exc.exception.code, "technical")

    @contextmanager
    def server(self):
        # Socket creation itself may be blocked by a restricted executor.
        try:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
        except OSError as err:
            self.skipTest(f"loopback sockets unavailable: {err}")
        cfg = self.config(
            "server",
            {
                "client-id": {
                    "url": "https://localhost",
                    "fingerprint": self.pin("client"),
                },
            },
        )
        received = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def _respond(self, code, payload):
                data = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                assert self.path == "/internal/v1/profiles"
                self._respond(200, {"identity": peer_identity(self.connection, cfg)})

            def do_POST(self):
                identity = peer_identity(self.connection, cfg)
                if self.path != "/internal/v1/execute" or not identity:
                    self._respond(403, {"error": "forbidden"})
                    return
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                received.append(req)
                if req["id"] == "full":
                    self._respond(429, {"error": "overloaded"})
                elif req["id"] == "failed":
                    self._respond(500, {"error": "technical"})
                else:
                    self._respond(200, {"text": "OK"})

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.socket = tls_server(cfg).wrap_socket(server.socket, server_side=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"https://127.0.0.1:{server.server_port}", received
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_authenticated_roundtrip_and_error_classification(self):
        with self.server() as (url, received):
            client = PeerClient(
                self.config(
                    "client",
                    {
                        "s": {"url": url, "fingerprint": self.pin("server")},
                    },
                )
            )
            self.assertEqual(client.get_profiles("s", 2), {"identity": "client-id"})
            job = dict(
                owner="app",
                id="ok",
                profile="ocr",
                priority=1,
                deadline=100,
                image="Zm9v",
                token="not forwarded",
            )
            self.assertEqual(client.execute("s", job, 2), {"text": "OK"})
            self.assertNotIn("token", received[0])
            self.assertEqual(received[0]["image"], "Zm9v")
            for identifier, code, ambiguous in (
                ("full", "overloaded", False),
                ("failed", "technical", True),
            ):
                with self.assertRaises(PeerError) as exc:
                    client.execute("s", {**job, "id": identifier}, 2)
                self.assertEqual(
                    (exc.exception.code, exc.exception.ambiguous), (code, ambiguous)
                )
            with self.assertRaises(PeerError):
                client.get_profiles("not-allowed", 2)
