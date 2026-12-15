"""Owner-side dispatch and HTTP API. Peers execute jobs, never forward them."""

import base64
import binascii
import concurrent.futures
import hashlib
import hmac
import logging
import math
import re
import threading
import time
from urllib.parse import urlsplit

from .clock import Clock
from .store import Conflict, Full, Store
from .transport import PeerClient, PeerError, peer_identity
from .worker import Worker, WorkerError

LOG = logging.getLogger(__name__)
LEVELS = {"low": 0, "normal": 1, "high": 2}
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z")
STATUS = {
    "invalid_input": 400,
    "unauthorized": 401,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "overloaded": 429,
    "unavailable": 503,
    "clock": 503,
    "technical": 502,
    "deadline": 408,
}
LIMITS = {
    "max_running": 2,
    "max_queued": 32,
    "max_queue_bytes": 64 * 1024**2,
    "max_storage_bytes": 128 * 1024**2,
    "max_jobs": 512,
    "max_dispatch": 8,
    "max_attempts": 2,
    "max_admissions": 4,
    "max_body_bytes": 24 * 1024**2,
    "max_connections": 32,
    "max_deadline_seconds": 300,
    "retention_seconds": 3600,
    "aging_seconds": 2,
    "peer_ttl_seconds": 3,
    "min_retry_seconds": 0.12,
    "peer_poll_seconds": 0.5,
    "peer_timeout_seconds": 0.5,
    "max_peer_attempt_seconds": 30,
}


class APIError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def valid_id(value):
    return isinstance(value, str) and IDENT.fullmatch(value) is not None


def finite_number(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def app_config(config):
    apps = config.get("apps", {})
    if not isinstance(apps, dict):
        raise ValueError("apps must be a mapping")
    hashes = set()
    for app, spec in apps.items():
        key = spec.get("token_sha256", "")
        if not valid_id(app) or not re.fullmatch(r"[a-f0-9]{64}", key) or key in hashes:
            raise ValueError("Each app requires a unique SHA-256 token digest")
        hashes.add(key)
        profiles = spec.get("profiles")
        if (
            not isinstance(profiles, list)
            or not profiles
            or not all(map(valid_id, profiles))
        ):
            raise ValueError("App requires an explicit profile allowlist")
        default = spec.get("default_priority", "normal")
        maximum = spec.get("max_priority", "normal")
        if (
            default not in LEVELS
            or maximum not in LEVELS
            or LEVELS[default] > LEVELS[maximum]
        ):
            raise ValueError("Invalid app priority policy")
    return apps


class Node:
    def __init__(self, config, *, clock=None, worker=None, client=None):
        self.config = config
        self.id = config.get("node_id")
        if not valid_id(self.id) or self.id in config.get("peers", {}):
            raise ValueError("Invalid node identity or self in peer list")
        self.apps = app_config(config)
        self.limits = LIMITS | config.get("limits", {})
        for key, value in self.limits.items():
            if key not in LIMITS or not finite_number(value) or value <= 0:
                raise ValueError(f"Incorrect limit: {key}")
            if key.startswith("max_") and type(value) is not int:
                raise ValueError(f"Expected whole number for {key}")
        if self.limits["max_attempts"] > self.limits["max_admissions"]:
            raise ValueError("max_admissions cannot be smaller than max_attempts")
        self.clock = clock or Clock(config.get("clock", {}))
        self.peer_ids = tuple(config.get("peers", {}))
        self.client = client or (PeerClient(config) if self.peer_ids else None)
        self.store = Store(
            config["state_path"],
            self.limits["max_storage_bytes"],
            self.limits["retention_seconds"],
            self.limits["max_jobs"],
        )
        self.worker = worker or Worker(
            config.get("profiles", {}),
            max_running=self.limits["max_running"],
            max_queued=self.limits["max_queued"],
            max_queue_bytes=self.limits["max_queue_bytes"],
            aging_seconds=self.limits["aging_seconds"],
            now=self.clock.now,
        )
        self.stop_event = threading.Event()
        self.wake = threading.Event()
        self.lock = threading.Lock()
        self.admission_lock = threading.Lock()
        self.target_lock = threading.Lock()
        self.reservations = {}
        self.active = set()
        self.interrupted = set()
        self.peer_status = {}
        self.recent = {}
        self.observed = {}
        self.transfer = {}
        self.recovered = False
        self.pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=self.limits["max_dispatch"], thread_name_prefix="dispatch"
        )
        self.runner = threading.Thread(target=self._loop, name="owner", daemon=True)
        self.discovery = threading.Thread(
            target=self._discover, name="peers", daemon=True
        )
        self.runner.start()
        self.discovery.start()

    def close(self):
        self.stop_event.set()
        self.wake.set()
        self.worker.close()
        self.runner.join()
        self.discovery.join()
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.store.close()

    def app(self, authorization):
        if (
            not authorization
            or not authorization.startswith("Bearer ")
            or len(authorization) > 1024
        ):
            raise APIError("unauthorized")
        token = authorization[7:]
        if not token:
            raise APIError("unauthorized")
        digest = hashlib.sha256(token.encode()).hexdigest()
        found = None
        for app, spec in self.apps.items():
            if hmac.compare_digest(spec["token_sha256"], digest):
                found = (app, spec)
        if found is None:
            raise APIError("unauthorized")
        return found

    def _job(self, body, *, app=None):
        base = {"id", "profile", "priority", "deadline", "image"}
        if not isinstance(body, dict) or set(body) - (
            base if app else base | {"owner"}
        ):
            raise APIError("invalid_input")
        if not all(valid_id(body.get(key)) for key in ("id", "profile")):
            raise APIError("invalid_input")
        deadline = body.get("deadline")
        if not finite_number(deadline) or deadline <= 0:
            raise APIError("invalid_input")
        if deadline > self.clock.now() + self.limits["max_deadline_seconds"]:
            raise APIError("invalid_input")
        if app:
            owner, policy = app
            priority = body.get("priority", policy.get("default_priority", "normal"))
            if not isinstance(priority, str) or priority not in LEVELS:
                raise APIError("invalid_input")
            if (
                body["profile"] not in policy["profiles"]
                or LEVELS[priority] > LEVELS[policy.get("max_priority", "normal")]
            ):
                raise APIError("forbidden")
            priority = LEVELS[priority]
        else:
            owner = body.get("owner")
            priority = body.get("priority")
            if (
                not valid_id(owner)
                or type(priority) is not int
                or priority not in LEVELS.values()
            ):
                raise APIError("invalid_input")
        try:
            image = base64.b64decode(body.get("image", ""), validate=True)
        except (binascii.Error, ValueError, TypeError):
            raise APIError("invalid_input") from None
        if not image or len(image) > min(self.limits["max_queue_bytes"], 16 * 1024**2):
            raise APIError("invalid_input")
        return (
            owner,
            {
                "id": body["id"],
                "profile": body["profile"],
                "priority": priority,
                "deadline": float(deadline),
                "image": base64.b64encode(image).decode("ascii"),
            },
            image,
        )

    @staticmethod
    def public(job):
        return {
            k: v
            for k, v in job.items()
            if k not in {"image", "fingerprint", "request_hash", "owner"}
        }

    def submit(self, app, body):
        if not self.clock.ready():
            raise APIError("clock")
        owner, job, _ = self._job(body, app=app)
        with self.admission_lock:
            now = self.clock.now()
            existing = self.store.get(owner, job["id"], now)
            if existing is None:
                if job["deadline"] <= now:
                    raise APIError("deadline")
                count, queued_bytes = self.store.pending_usage()
                if (
                    count >= self.limits["max_queued"]
                    or queued_bytes + len(job["image"]) > self.limits["max_queue_bytes"]
                ):
                    raise APIError("overloaded")
            try:
                result, created = self.store.submit(owner, job, now)
            except Conflict:
                raise APIError("conflict") from None
            except Full:
                raise APIError("overloaded") from None
        self.wake.set()
        return (202 if created else 200), self.public(result)

    def get(self, owner, identity):
        # Do not let an unreliable clock purge retained results or declare expirations.
        if not self.clock.ready():
            raise APIError("clock")
        item = self.store.get(owner, identity, self.clock.now())
        if item is None:
            raise APIError("not_found")
        return self.public(item)

    def profiles(self):
        if not self.clock.ready():
            raise APIError("clock")
        return self.worker.status()

    def execute(self, body):
        if not self.clock.ready():
            raise APIError("clock")
        _, job, image = self._job(body)
        try:
            return self.worker.run(
                job["profile"], job["priority"], job["deadline"], image
            )
        except WorkerError as exc:
            raise APIError(exc.code) from None

    def status(self):
        with self.lock:
            peers = {
                name: {
                    "reachable": (
                        name in self.peer_status
                        and time.monotonic() - self.peer_status[name][0]
                        <= self.limits["peer_ttl_seconds"]
                    )
                }
                for name in self.peer_ids
            }
            recent = dict(self.recent)
            execution = {key: dict(value) for key, value in self.observed.items()}
        return {
            "node": self.id,
            "clock": self.clock.status(),
            "profiles": self.worker.status(),
            "peers": peers,
            "jobs": self.store.counts(),
            "events": recent,
            "execution": execution,
        }

    def _record_attempt(self, peer, start, waited, outcome):
        with self.lock:
            stats = self.observed.setdefault(
                peer,
                {
                    "count": 0,
                    "total_wait_seconds": 0.0,
                    "total_turnaround_seconds": 0.0,
                },
            )
            stats["count"] += 1
            stats["total_wait_seconds"] += max(0.0, waited)
            stats["total_turnaround_seconds"] += max(0.0, time.monotonic() - start)
            key = "result_" + (
                outcome if outcome in STATUS or outcome == "succeeded" else "other"
            )
            self.recent[key] = self.recent.get(key, 0) + 1

    def _discover(self):
        if not self.peer_ids:
            return
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=min(8, len(self.peer_ids))
        ) as pool:
            while not self.stop_event.is_set():

                def poll(peer):
                    start = time.monotonic()
                    try:
                        profiles = self.client.get_profiles(
                            peer, self.limits["peer_timeout_seconds"]
                        )
                    except PeerError:
                        with self.lock:
                            self.peer_status.pop(peer, None)
                    else:
                        with self.lock:
                            self.peer_status[peer] = (
                                time.monotonic(),
                                profiles,
                                time.monotonic() - start,
                            )
                        self.wake.set()

                list(pool.map(poll, self.peer_ids))
                self.stop_event.wait(self.limits["peer_poll_seconds"])

    def _candidates(self, job):
        profile = job["profile"]
        entries = []
        own = self.worker.status().get(profile)
        if own and own.get("ready"):
            entries.append((self._estimate(self.id, profile, own), self.id))
        now = time.monotonic()
        with self.lock:
            peers = dict(self.peer_status)
            transfer = dict(self.transfer)
        for peer, (seen, profiles, rtt) in peers.items():
            remote = profiles.get(profile) if isinstance(profiles, dict) else None
            if (
                now - seen > self.limits["peer_ttl_seconds"]
                or not isinstance(remote, dict)
                or remote.get("ready") is not True
            ):
                continue
            estimate = remote.get("estimate_seconds")
            if finite_number(estimate) and estimate >= 0:
                # The discovery RTT is a floor; successful data-plane calls
                # update an approximate residual transfer cost for this peer.
                tx = max(rtt + len(job["image"]) / 10_000_000, transfer.get(peer, 0))
                entries.append((self._estimate(peer, profile, remote) + tx, peer))
        return sorted(entries)

    def _estimate(self, peer, profile, view):
        estimate = view.get("estimate_seconds", 1.0)
        service = view.get("service_seconds")
        parallelism = view.get("parallelism")
        queued, running = view.get("queued"), view.get("running")
        if (
            finite_number(service)
            and service > 0
            and type(parallelism) is int
            and parallelism > 0
            and type(queued) is int
            and queued >= 0
            and type(running) is int
            and running >= 0
        ):
            planned = self.reservations.get((peer, profile), 0)
            extra = max(0, planned - queued - running)
            estimate += service * extra / parallelism
        return estimate

    def _select(self, job, excluded):
        with self.target_lock:
            for _, peer in self._candidates(job):
                if peer not in excluded:
                    key = (peer, job["profile"])
                    self.reservations[key] = self.reservations.get(key, 0) + 1
                    return key
        return None

    def _release_target(self, key):
        with self.target_lock:
            count = self.reservations[key]
            if count == 1:
                del self.reservations[key]
            else:
                self.reservations[key] = count - 1

    def _loop(self):
        while not self.stop_event.is_set():
            try:
                if not self.clock.ready():
                    self.recovered = False
                else:
                    with self.lock:
                        active = len(self.active)
                    now = self.clock.now()
                    if not self.recovered and not active:
                        self.store.restore(now, self.limits["max_attempts"])
                        with self.lock:
                            delayed = self.interrupted.copy()
                        for owner, uid, attempt in delayed:
                            if attempt >= self.limits["max_attempts"]:
                                self.store.finish(
                                    owner, uid, now, error="technical", attempt=attempt
                                )
                            else:
                                self.store.retry(
                                    owner, uid, now, "uncertain", attempt=attempt
                                )
                            with self.lock:
                                self.interrupted.discard((owner, uid, attempt))
                        self.recovered = True
                    if self.recovered and active < self.limits["max_dispatch"]:

                        def ranking(job, snapshot_time=now):
                            age = max(0, snapshot_time - job["accepted_at"])
                            effective = min(
                                2,
                                job["priority"]
                                + int(age / self.limits["aging_seconds"]),
                            )
                            return (
                                -effective,
                                job["accepted_at"],
                                job["owner"],
                                job["id"],
                            )

                        for job in sorted(self.store.ready(now), key=ranking):
                            identity = (job["owner"], job["id"])
                            with self.lock:
                                if identity in self.active:
                                    continue
                                if len(self.active) >= self.limits["max_dispatch"]:
                                    break
                                self.active.add(identity)
                            self.pool.submit(self._dispatch, job)
            except Exception:
                LOG.error("Dispatch loop failed; retrying on next check")
            self.wake.wait(0.05)
            self.wake.clear()

    def _dispatch(self, job):
        owner, uid = job["owner"], job["id"]
        tried = 0
        excluded = set()
        running_attempt = None
        reserved = None
        try:
            if not self.clock.ready() or self.stop_event.is_set():
                return
            last = "unavailable"
            while (
                tried < self.limits["max_admissions"]
                and self.clock.ready()
                and not self.stop_event.is_set()
            ):
                if reserved is not None:
                    self._release_target(reserved)
                    reserved = None
                reserved = self._select(job, excluded)
                if reserved is None:
                    # Give initial authenticated discovery a brief chance to populate.
                    if (
                        not tried
                        and self.peer_ids
                        and self.clock.now() - job["accepted_at"]
                        < self.limits["peer_poll_seconds"]
                    ):
                        time.sleep(0.04)
                        return
                    break
                peer = reserved[0]
                excluded.add(peer)
                now = self.clock.now()
                if now >= job["deadline"]:
                    last = "deadline"
                    break
                attempt = self.store.start(
                    owner, uid, peer, now, self.limits["max_attempts"]
                )
                if attempt is None:
                    return
                tried += 1
                running_attempt = attempt["attempts"]
                started = time.monotonic()
                waited = now - job["accepted_at"]
                try:
                    if peer == self.id:
                        result = self.worker.run(
                            job["profile"],
                            job["priority"],
                            job["deadline"],
                            base64.b64decode(job["image"]),
                        )
                    else:
                        start = time.monotonic()
                        with self.lock:
                            predicted = (
                                self.peer_status.get(peer, (0, {}, 0))[1]
                                .get(job["profile"], {})
                                .get("estimate_seconds", 0)
                            )
                        timeout = min(
                            job["deadline"] - now,
                            self.limits["max_peer_attempt_seconds"],
                        )
                        result = self.client.execute(peer, job, timeout)
                        elapsed = max(0.0, time.monotonic() - start - predicted)
                        with self.lock:
                            self.transfer[peer] = (
                                0.7 * self.transfer.get(peer, elapsed) + 0.3 * elapsed
                            )
                except (WorkerError, PeerError) as exc:
                    self._record_attempt(peer, started, waited, exc.code)
                    if not self.clock.ready():
                        return
                    now = self.clock.now()
                    last = exc.code
                    if last in {"unavailable", "overloaded", "clock"} and not getattr(
                        exc, "ambiguous", False
                    ):
                        self.store.reject(
                            owner, uid, now, last, attempt=running_attempt
                        )
                        running_attempt = None
                        continue
                    if (last == "technical" or getattr(exc, "ambiguous", False)) and (
                        attempt["attempts"] < self.limits["max_attempts"]
                        and job["deadline"] - now >= self.limits["min_retry_seconds"]
                    ):
                        self.store.retry(
                            owner, uid, now, "technical", attempt=running_attempt
                        )
                        running_attempt = None
                        last = "technical"
                        continue
                    self.store.finish(
                        owner, uid, now, error=last, attempt=running_attempt
                    )
                    running_attempt = None
                    return
                else:
                    if self.clock.ready():
                        committed = self.store.finish(
                            owner,
                            uid,
                            self.clock.now(),
                            result=result,
                            attempt=running_attempt,
                            clock=self.clock.now,
                        )
                        outcome = (
                            "succeeded"
                            if committed and committed["state"] == "succeeded"
                            else ((committed or {}).get("error") or "technical")
                        )
                        self._record_attempt(peer, started, waited, outcome)
                        running_attempt = None
                    return
            if self.clock.ready() and not self.stop_event.is_set():
                self.store.finish(owner, uid, self.clock.now(), error=last)
        except Exception:
            LOG.error("Dispatch failed while handling a job")
            if self.clock.ready():
                try:
                    self.store.finish(
                        owner,
                        uid,
                        self.clock.now(),
                        error="technical",
                        attempt=running_attempt,
                    )
                    running_attempt = None
                except Exception:
                    LOG.error("Could not persist the dispatch failure")
        finally:
            if reserved is not None:
                self._release_target(reserved)
            with self.lock:
                if running_attempt is not None:
                    self.interrupted.add((owner, uid, running_attempt))
                    self.recovered = False
                key = "dispatches"
                self.recent[key] = self.recent.get(key, 0) + tried
                self.active.discard((owner, uid))
            self.wake.set()


def route(handler, method, raw_path, authorization, body=None, connection=None):
    """Pure HTTP route contract; request framing lives in the server."""
    path = urlsplit(raw_path).path
    if path.startswith("/internal/"):
        if peer_identity(connection, handler.config) is None:
            raise APIError("forbidden")
        if method == "GET" and path == "/internal/v1/profiles":
            return 200, handler.profiles()
        if method == "POST" and path == "/internal/v1/execute":
            return 200, handler.execute(body)
        raise APIError("not_found")
    app = handler.app(authorization)
    if method == "POST" and path == "/v1/jobs":
        return handler.submit(app, body)
    if method == "GET" and path == "/v1/status":
        if not app[1].get("operator", False):
            raise APIError("forbidden")
        return 200, handler.status()
    if method == "GET" and path.startswith("/v1/jobs/"):
        identity = path.removeprefix("/v1/jobs/")
        if valid_id(identity):
            return 200, handler.get(app[0], identity)
    raise APIError("not_found")
