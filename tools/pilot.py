"""Run the controlled local 3-IPC HTTPS/mTLS pilot; no real-device claims."""

import argparse
import base64
import concurrent.futures
import hashlib
import http.client
import json
import os
import secrets
import shutil
import socket
import ssl
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from demo_pki import create_pki

ROOT = Path(__file__).resolve().parents[1]
DELAY_PROFILE = "control.delay.v1"
OCR_PROFILE = "ocr.en.v1"
TERMINAL = frozenset({"succeeded", "failed", "expired"})
NODES = ("a", "b", "c")


def _ports(count):
    # Hold the temporary reservations together to avoid assigning duplicates.
    sockets = [socket.socket() for _ in range(count)]
    try:
        for sock in sockets:
            sock.bind(("127.0.0.1", 0))
        return [sock.getsockname()[1] for sock in sockets]
    finally:
        for sock in sockets:
            sock.close()


def _request(port, ctx, token, method, route, payload=None):
    connection = http.client.HTTPSConnection(
        "127.0.0.1", port, context=ctx, timeout=2.0
    )
    try:
        headers = {"Authorization": f"Bearer {token}"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload, allow_nan=False).encode()
        connection.request(method, route, body, headers)
        response = connection.getresponse()
        raw = response.read(2 * 1024 * 1024 + 1)
        if len(raw) > 2 * 1024 * 1024:
            raise RuntimeError("unbounded pilot API response")
        return response.status, json.loads(raw)
    finally:
        connection.close()


def _wait_status(procs, request):
    stop = time.monotonic() + 10
    last = None
    while time.monotonic() < stop:
        if any(proc.poll() is not None for proc in procs):
            raise RuntimeError("pilot node terminated before readiness")
        try:
            code, status = request("GET", "/v1/status")
            last = code
            if code == 200 and status.get("clock", {}).get("ready", True):
                return
        except (OSError, ValueError, http.client.HTTPException):
            pass
        time.sleep(0.06)
    raise RuntimeError(f"pilot node did not become ready (last HTTP status: {last})")


def _trial(work, identities, *, distributed, jobs, budget, delay, ocr):
    work.mkdir(mode=0o700)
    names = NODES if distributed else ("a",)
    ports = dict(zip(names, _ports(len(names)), strict=True))
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    tls = ssl.create_default_context(cafile=identities["a"]["ca"])

    def request(node, method, route, payload=None):
        return _request(ports[node], tls, token, method, route, payload)

    procs, streams = [], []
    try:
        for name in names:
            node = work / name
            node.mkdir(mode=0o700)
            profiles = (
                {
                    DELAY_PROFILE: {
                        "kind": "delay",
                        "parallelism": 1,
                        "delay_seconds": delay,
                        "estimated_seconds": delay,
                    },
                    OCR_PROFILE: {"kind": "ocr", "parallelism": 1, "language": "eng"},
                }
                if name != "c"
                else {}
            )
            config = {
                "node_id": name,
                "host": "127.0.0.1",
                "port": ports[name],
                "state_path": str(node / "jobs.sqlite"),
                **{k: identities[name][k] for k in ("cert", "key", "ca")},
                "peers": {
                    peer: {
                        "url": f"https://127.0.0.1:{ports[peer]}",
                        "fingerprint": identities[peer]["fingerprint"],
                    }
                    for peer in names
                    if peer != name
                },
                "apps": {
                    "pilot": {
                        "token_sha256": token_hash,
                        "profiles": [DELAY_PROFILE, OCR_PROFILE],
                        "max_priority": "high",
                        "default_priority": "normal",
                        "operator": True,
                    }
                },
                "profiles": profiles,
                "clock": {"trust_local": True},
                "limits": {
                    "max_running": 1,
                    "max_queued": jobs + 4,
                    "max_queue_bytes": 4 * 1024 * 1024,
                    "max_storage_bytes": 8 * 1024 * 1024,
                    "max_dispatch": jobs + 4,
                    "max_attempts": 2,
                    "max_admissions": 4,
                },
            }
            config_file = node / "node.json"
            config_file.write_text(json.dumps(config), encoding="utf-8")
            config_file.chmod(0o600)
            log = (node / "server.log").open("xb")
            streams.append(log)
            procs.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "distributededge",
                        "--config",
                        str(config_file),
                    ],
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
            )
        for name in names:
            _wait_status(procs, lambda method, route, n=name: request(n, method, route))

        def job(node, ident, profile, data, deadline):
            started = time.monotonic()
            code, submitted = request(
                node,
                "POST",
                "/v1/jobs",
                {
                    "id": ident,
                    "profile": profile,
                    "priority": "normal",
                    "deadline": deadline,
                    "image": base64.b64encode(data).decode(),
                },
            )
            if code not in {200, 201, 202}:
                return {
                    "state": "rejected",
                    "error": submitted.get("error"),
                    "http": code,
                }
            while time.time() < deadline + 3:
                code, status = request(node, "GET", f"/v1/jobs/{ident}")
                if code == 200 and status.get("state") in TERMINAL:
                    nominal = status.get("completed_at")
                    return {
                        "state": status["state"],
                        "executor": status.get("executor"),
                        "completion_seconds": round(time.monotonic() - started, 3),
                        "durable_before_deadline": isinstance(nominal, (int, float))
                        and nominal <= deadline,
                        "result": status.get("result"),
                        "error": status.get("error"),
                    }
                time.sleep(0.035)
            return {"state": "poll_timeout"}

        # Before the timed burst, C (which has no profiles of its own) must reach A/B.
        # Startup discovery is outside the measurement.
        shared_probe = None
        ocr_probe = None
        if distributed:
            shared_probe = job(
                "c", "probe-shared", DELAY_PROFILE, b"probe", time.time() + 8
            )
            if shared_probe["state"] != "succeeded" or shared_probe.get(
                "executor"
            ) not in {"a", "b"}:
                raise RuntimeError(
                    f"C could not use another IPC's profile: {shared_probe}"
                )
            if ocr:
                ocr_probe = job("c", "probe-ocr", OCR_PROFILE, ocr, time.time() + 8)
                result = ocr_probe.get("result") or {}
                if (
                    ocr_probe["state"] != "succeeded"
                    or ocr_probe.get("executor") not in {"a", "b"}
                    or "EDGE 123" not in result.get("text", "")
                ):
                    raise RuntimeError(
                        "C did not receive expected structured CPU OCR output"
                    )

        deadline = time.time() + budget
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = [
                pool.submit(
                    job, "a", f"burst-{i:03d}", DELAY_PROFILE, b"load", deadline
                )
                for i in range(jobs)
            ]
            rows = [future.result() for future in futures]
        succeeded = [x for x in rows if x["state"] == "succeeded"]
        if any(not x["durable_before_deadline"] for x in succeeded):
            raise RuntimeError(
                "success without a durable completion timestamp before deadline"
            )
        by_executor = {}
        for row in succeeded:
            target = row["executor"]
            by_executor[target] = by_executor.get(target, 0) + 1
        partition = False
        if distributed:

            def stop_node(name):
                proc = procs[names.index(name)]
                proc.terminate()
                proc.wait(timeout=4)
                limit = time.monotonic() + 5
                while time.monotonic() < limit:
                    code, status = request("c", "GET", "/v1/status")
                    if code == 200 and not status["peers"][name]["reachable"]:
                        return
                    time.sleep(0.05)
                raise RuntimeError(f"Peer {name} did not disappear from discovery")

            stop_node("a")
            remaining = job(
                "c", "partition-with-b", DELAY_PROFILE, b"still-local", time.time() + 5
            )
            if remaining["state"] != "succeeded" or remaining["executor"] != "b":
                raise RuntimeError("The reachable subgroup did not continue on B")
            status, _ = request("c", "GET", "/v1/jobs/burst-000")
            if status != 404:
                raise RuntimeError("C should not take ownership of A's jobs")
            stop_node("b")
            isolated = job(
                "c", "partition-alone", DELAY_PROFILE, b"isolated", time.time() + 5
            )
            if isolated["state"] != "failed" or isolated.get("error") != "unavailable":
                raise RuntimeError("Isolated C did not report profile unavailability")
            partition = True
        return {
            "submitted": jobs,
            "succeeded_in_time": len(succeeded),
            "terminal_states": {
                state: sum(row["state"] == state for row in rows)
                for state in sorted({row["state"] for row in rows})
            },
            "succeeded_by_executor": by_executor,
            "median_observed_completion_seconds": (
                statistics.median(x["completion_seconds"] for x in succeeded)
                if succeeded
                else None
            ),
            "shared_profile_executor": shared_probe.get("executor")
            if shared_probe
            else None,
            "cpu_ocr_verified": ocr_probe is not None,
            "peer_loss_verified": partition,
        }
    finally:
        for process in procs:
            if process.poll() is None:
                process.terminate()
        for process in procs:
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
        for log in streams:
            log.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--budget", type=float, default=1.6)
    parser.add_argument("--delay", type=float, default=0.32)
    parser.add_argument(
        "--skip-ocr", action="store_true", help="explicitly skip real OCR"
    )
    parser.add_argument(
        "--report", metavar="PATH", type=Path, help="new JSON output file"
    )
    args = parser.parse_args()
    if not (
        1 <= args.jobs <= 32 and 0.1 <= args.budget <= 20 and 0.02 <= args.delay <= 5
    ):
        parser.error("pilot limits: 1–32 jobs, 0.1–20s budget, 0.02–5s delay")
    if args.report and args.report.exists():
        parser.error("report path already exists")
    with tempfile.TemporaryDirectory(prefix="edge-pilot-") as directory:
        root = Path(directory)
        identities = create_pki(root / "pki", list(NODES))
        ocr = None
        if not args.skip_ocr:
            if not (shutil.which("convert") and shutil.which("tesseract")):
                parser.error(
                    "real OCR needs Tesseract English and ImageMagick; or use --skip-ocr"
                )
            image = root / "probe.png"
            subprocess.run(
                [
                    "convert",
                    "-size",
                    "450x160",
                    "xc:white",
                    "-font",
                    "DejaVu-Sans",
                    "-fill",
                    "black",
                    "-pointsize",
                    "52",
                    "-gravity",
                    "center",
                    "-annotate",
                    "0",
                    "EDGE 123",
                    str(image),
                ],
                check=True,
                timeout=6,
                env={**os.environ, "XDG_CACHE_HOME": str(root)},
            )
            ocr = image.read_bytes()
        local = _trial(
            root / "local",
            identities,
            distributed=False,
            jobs=args.jobs,
            budget=args.budget,
            delay=args.delay,
            ocr=None,
        )
        cluster = _trial(
            root / "cluster",
            identities,
            distributed=True,
            jobs=args.jobs,
            budget=args.budget,
            delay=args.delay,
            ocr=ocr,
        )
    report = {
        "scope": "local process pilot, no device or real-time assurance",
        "same_burst": {
            "jobs": args.jobs,
            "deadline_budget_seconds": args.budget,
            "service_delay_seconds": args.delay,
            "slots_per_ipc": 1,
        },
        "local_only": local,
        "distributed": cluster,
        "passed": cluster["succeeded_in_time"] > local["succeeded_in_time"],
    }
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        with args.report.open("x", encoding="utf-8") as file:
            file.write(encoded)
    print(encoded, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
