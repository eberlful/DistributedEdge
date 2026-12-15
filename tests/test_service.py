import base64
import hashlib
import http.client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from distributededge.__main__ import Server
from distributededge.clock import Clock
from distributededge.service import Node
from distributededge.store import Store
from distributededge.transport import PeerError


def policy(token, operator=False):
    return {
        "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
        "profiles": ["test.v1"],
        "max_priority": "normal",
        "operator": operator,
    }


def job(name="first", seconds=3):
    return {
        "id": name,
        "profile": "test.v1",
        "priority": "normal",
        "deadline": time.time() + seconds,
        "image": base64.b64encode(b"test").decode(),
    }


class LossyPeer:
    def __init__(self):
        self.calls = []

    def get_profiles(self, peer, timeout):
        return {
            "test.v1": {
                "ready": True,
                "estimate_seconds": 0.01 if peer == "fast" else 0.3,
            }
        }

    def execute(self, peer, job, timeout):
        self.calls.append((peer, job["id"], job["deadline"]))
        if peer == "fast":
            raise PeerError("technical", "lost reply", ambiguous=True)
        return {"text": "fallback", "words": []}


class ServiceTests(unittest.TestCase):
    def config(self, path, **changes):
        return {
            "node_id": "a",
            "state_path": str(path),
            "apps": {"one": policy("one", operator=True), "two": policy("two")},
            "profiles": {"test.v1": {"kind": "delay", "delay_seconds": 0.04}},
            "clock": {"trust_local": True},
            **changes,
        }

    def start(self, config, **kwargs):
        server = Server(("127.0.0.1", 0), Node(config, **kwargs), None)
        thread = threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.03}
        )
        thread.start()

        def cleanup():
            server.shutdown()
            server.server_close()
            thread.join()
            server.node.close()

        self.addCleanup(cleanup)
        return server

    def request(self, server, method, path, body=None, token="one"):
        con = http.client.HTTPConnection(*server.server_address, timeout=2)
        try:
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = "Bearer " + token
            con.request(
                method, path, json.dumps(body) if body is not None else None, headers
            )
            r = con.getresponse()
            return r.status, json.loads(r.read())
        finally:
            con.close()

    def wait(self, server, identity):
        end = time.monotonic() + 4
        while time.monotonic() < end:
            code, item = self.request(server, "GET", "/v1/jobs/" + identity)
            if code == 200 and item.get("state") in {"succeeded", "failed", "expired"}:
                return item
            time.sleep(0.025)
        self.fail(f"No terminal record: {identity}")

    def setup_path(self):
        members = tempfile.TemporaryDirectory()
        self.addCleanup(members.cleanup)
        return Path(members.name) / "jobs.db"

    def test_owner_auth_idempotency_priority_and_no_relay(self):
        server = self.start(self.config(self.setup_path()))
        submitted = job()
        self.assertEqual(
            self.request(server, "POST", "/v1/jobs", submitted, token=None)[0], 401
        )
        self.assertEqual(
            self.request(server, "POST", "/v1/jobs", submitted | {"priority": "high"})[
                0
            ],
            403,
        )
        self.assertEqual(
            self.request(server, "POST", "/internal/v1/execute", submitted)[0], 403
        )
        code, first = self.request(server, "POST", "/v1/jobs", submitted)
        self.assertEqual(code, 202)
        self.assertEqual(first["deadline"], submitted["deadline"])
        self.assertNotIn("image", first)
        self.assertEqual(self.request(server, "POST", "/v1/jobs", submitted)[0], 200)
        self.assertEqual(
            self.request(server, "POST", "/v1/jobs", submitted | {"image": "Yg=="})[0],
            409,
        )
        self.assertEqual(
            self.request(server, "GET", "/v1/jobs/first", token="two")[0], 404
        )
        self.assertEqual(self.request(server, "GET", "/v1/status", token="two")[0], 403)
        item = self.wait(server, "first")
        self.assertEqual(
            (item["state"], item["attempts"], item["executor"]), ("succeeded", 1, "a")
        )

    def test_restarts_running_jobs_once_after_clock_recovers(self):
        db = self.setup_path()
        submission = job("in-flight")
        original = Store(db, 100000, 30)
        original.submit("one", submission | {"priority": 1}, time.time())
        original.start("one", "in-flight", "lost-peer", time.time(), 2)
        original.close()
        good = threading.Event()
        restored_clock = Clock(
            {"poll_seconds": 0.04, "stable_samples": 1}, sync_probe=good.is_set
        )
        server = self.start(self.config(db), clock=restored_clock)
        self.assertEqual(self.request(server, "GET", "/v1/jobs/in-flight")[0], 503)
        self.assertEqual(self.request(server, "POST", "/v1/jobs", job("gated"))[0], 503)
        good.set()
        item = self.wait(server, "in-flight")
        self.assertEqual((item["state"], item["attempts"]), ("succeeded", 2))
        self.assertEqual(item["deadline"], submission["deadline"])

    def test_ambiguous_remote_outcome_retries_once_on_another_peer(self):
        client = LossyPeer()
        server = self.start(
            self.config(
                self.setup_path(), profiles={}, peers={"fast": {}, "backup": {}}
            ),
            client=client,
        )
        submitted = job()
        self.assertEqual(self.request(server, "POST", "/v1/jobs", submitted)[0], 202)
        item = self.wait(server, "first")
        self.assertEqual(
            (item["state"], item["attempts"], item["executor"]),
            ("succeeded", 2, "backup"),
        )
        self.assertEqual(
            client.calls,
            [
                ("fast", "first", submitted["deadline"]),
                ("backup", "first", submitted["deadline"]),
            ],
        )
