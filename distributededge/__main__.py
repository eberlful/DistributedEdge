"""Run an explicitly configured inference node."""

import argparse
import ipaddress
import json
import logging
import signal
import socket
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .service import STATUS, APIError, Node, route
from .transport import peer_identity, tls_server


class Handler(BaseHTTPRequestHandler):
    server_version = "DistributedEdge"
    sys_version = ""

    def log_message(self, *_):
        # Requests and OCR payloads are not sampled into operation logs.
        pass

    def do_GET(self):
        self.respond("GET")

    def do_POST(self):
        self.respond("POST")

    def respond(self, method):
        self.close_connection = True
        node = self.server.node
        reserved = 0
        try:
            body = None
            if method == "POST":
                # Reject unauthenticated callers before allocating their body.
                if self.path.startswith("/internal/"):
                    if peer_identity(self.connection, node.config) is None:
                        raise APIError("forbidden")
                else:
                    node.app(self.headers.get("Authorization"))
                if not node.clock.ready():
                    raise APIError("clock")
                if (
                    self.headers.get("Transfer-Encoding")
                    or len(self.headers.get_all("Content-Length", [])) != 1
                ):
                    raise APIError("invalid_input")
                if self.headers.get_content_type() != "application/json":
                    raise APIError("invalid_input")
                try:
                    length = int(self.headers["Content-Length"])
                    if length <= 0:
                        raise ValueError
                    if length > node.limits["max_body_bytes"]:
                        raise APIError("overloaded")
                    if not self.server.reserve_body(length):
                        raise APIError("overloaded")
                    reserved = length
                    raw = self.rfile.read(length)
                    if len(raw) != length:
                        raise ValueError
                    body = json.loads(raw)
                except (ValueError, RecursionError):
                    raise APIError("invalid_input") from None
            code, response = route(
                node,
                method,
                self.path,
                self.headers.get("Authorization"),
                body,
                self.connection,
            )
        except APIError as exc:
            code, response = STATUS.get(exc.code, 502), {"error": exc.code}
        except (socket.timeout, OSError):
            return
        except Exception:
            logging.getLogger(__name__).error("Request processing failed")
            code, response = 500, {"error": "technical"}
        finally:
            if reserved:
                self.server.release_body(reserved)
        try:
            payload = json.dumps(response, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)
        except OSError:
            pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, node, tls):
        self.node = node
        self.tls = tls
        self._body_bytes = 0
        self._body_lock = threading.Lock()
        self.slots = threading.BoundedSemaphore(node.limits["max_connections"])
        super().__init__(address, Handler)

    def reserve_body(self, size):
        with self._body_lock:
            if self._body_bytes + size > self.node.limits["max_queue_bytes"]:
                return False
            self._body_bytes += size
            return True

    def release_body(self, size):
        with self._body_lock:
            self._body_bytes -= size

    def get_request(self):
        connection, addr = super().get_request()
        try:
            connection.settimeout(4.0)
            if self.tls:
                connection = self.tls.wrap_socket(
                    connection, server_side=True, do_handshake_on_connect=False
                )
            return connection, addr
        except OSError:
            connection.close()
            raise

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        config = json.loads(args.config.read_text())
        host = config.get("host", "127.0.0.1")
        port = config.get("port", 8443)
        if config.get("allow_insecure_local") is True:
            if config.get("peers") or not ipaddress.ip_address(host).is_loopback:
                raise ValueError(
                    "Unencrypted mode is limited to loopback without peers"
                )
            tls = None
        else:
            tls = tls_server(config)
        node = Node(config)
        try:
            with Server((host, port), node, tls) as server:

                def stop(*_):
                    threading.Thread(target=server.shutdown, daemon=True).start()

                signal.signal(signal.SIGTERM, stop)
                signal.signal(signal.SIGINT, stop)
                print(
                    f"{config['node_id']} listening on {host}:{server.server_port}",
                    flush=True,
                )
                server.serve_forever(poll_interval=0.1)
        finally:
            node.close()
    except (ValueError, TypeError, KeyError, OSError, ssl.SSLError) as exc:
        parser.exit(2, f"Could not start node ({type(exc).__name__}): {exc}\n")


if __name__ == "__main__":
    main()
