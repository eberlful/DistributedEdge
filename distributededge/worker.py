"""Bounded local execution, with a CPU Tesseract adapter."""

import csv
import io
import math
import os
import re
import shutil
import signal
import struct
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass


class WorkerError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(eq=False)
class _Entry:
    profile: str
    priority: int
    deadline: float
    image: bytes
    waited_from: float
    number: int


def _dimensions(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 33:
        if data[8:16] == b"\x00\x00\x00\x0dIHDR":
            return struct.unpack(">II", data[16:24])
    if data.startswith(b"\xff\xd8"):
        i = 2
        while i + 4 < len(data):
            if data[i] != 255:
                break
            while i < len(data) and data[i] == 255:
                i += 1
            if i + 3 >= len(data):
                break
            m = data[i]
            n = int.from_bytes(data[i + 1 : i + 3], "big")
            if n < 2 or i + 1 + n > len(data):
                break
            if m in (0xC0, 0xC1, 0xC2) and n >= 8:
                h, w = struct.unpack(">HH", data[i + 4 : i + 8])
                return w, h
            if m in (0xDA, 0xD9):
                break
            i += n + 1
    raise WorkerError("invalid_input", "Expected a PNG or JPEG with valid dimensions")


class Worker:
    def __init__(
        self,
        profiles,
        *,
        max_running,
        max_queued,
        max_queue_bytes,
        aging_seconds,
        now=time.time,
    ):
        if (
            type(max_running) is not int
            or type(max_queued) is not int
            or type(max_queue_bytes) is not int
            or max_running < 1
            or min(max_queued, max_queue_bytes) < 0
            or not math.isfinite(aging_seconds)
            or aging_seconds <= 0
        ):
            raise ValueError("Invalid worker capacity")
        self.profiles = {k: dict(v) for k, v in profiles.items()}
        for p in self.profiles.values():
            if p.get("kind") not in {"ocr", "delay"}:
                raise ValueError("Unknown model adapter")
            p.setdefault("parallelism", 1)
            p.setdefault("delay_seconds", 0.1)
            p.setdefault(
                "estimated_seconds", p["delay_seconds"] if p["kind"] == "delay" else 0.5
            )
            p.setdefault("language", "eng")
            if (
                type(p["parallelism"]) is not int
                or p["parallelism"] < 1
                or any(
                    not math.isfinite(p[k]) or p[k] < 0
                    for k in ("delay_seconds", "estimated_seconds")
                )
                or not re.fullmatch(r"[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*", p["language"])
            ):
                raise ValueError("Invalid model configuration")
        self.now = now
        self._cv = threading.Condition()
        self._closed = False
        self._limit = max_running
        self._max_queued = max_queued
        self._max_bytes = max_queue_bytes
        self._aging = aging_seconds
        self._queue = []
        self._seq = 0
        self._running = dict.fromkeys(self.profiles, 0)
        self._estimate = {k: p["estimated_seconds"] for k, p in self.profiles.items()}
        self._failures = dict.fromkeys(self.profiles, 0)
        self._retry_after = dict.fromkeys(self.profiles, 0.0)
        self._tesseract = shutil.which("tesseract")
        self._languages = set()
        if self._tesseract and any(p["kind"] == "ocr" for p in self.profiles.values()):
            try:
                cp = subprocess.run(
                    [self._tesseract, "--list-langs"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                    check=True,
                )
                self._languages.update(cp.stdout.splitlines()[1:])
            except (OSError, subprocess.SubprocessError):
                pass

    def _ready(self, key):
        p = self.profiles[key]
        return (
            not self._closed
            and (
                p["kind"] == "delay"
                or (
                    self._tesseract
                    and all(x in self._languages for x in p["language"].split("+"))
                )
            )
            and self._failures[key] < 3
            and time.monotonic() >= self._retry_after[key]
        )

    def _space(self, profile):
        return (
            sum(self._running.values()) < self._limit
            and self._running[profile] < self.profiles[profile]["parallelism"]
        )

    def _next(self):
        real, wall = time.monotonic(), self.now()
        eligible = (
            e
            for e in self._queue
            if e.deadline > wall and self._ready(e.profile) and self._space(e.profile)
        )
        return min(
            eligible,
            key=lambda e: (
                -min(2, e.priority + int((real - e.waited_from) / self._aging)),
                e.number,
            ),
            default=None,
        )

    def run(self, profile, priority, deadline, image):
        if (
            type(priority) is not int
            or not 0 <= priority <= 2
            or not isinstance(image, bytes)
        ):
            raise WorkerError("invalid_input", "Invalid priority or input")
        if not isinstance(deadline, (float, int)) or not math.isfinite(deadline):
            raise WorkerError("invalid_input", "Invalid deadline")
        if profile not in self.profiles:
            raise WorkerError("unavailable", "Unknown model profile")
        p = self.profiles[profile]
        if len(image) > 16 * 1024 * 1024:
            raise WorkerError("invalid_input", "Input exceeds 16 MiB")
        if p["kind"] == "ocr":
            w, h = _dimensions(image)
            if min(w, h) <= 0 or max(w, h) > 8192 or w * h > 16_000_000:
                raise WorkerError("invalid_input", "Image dimensions exceed OCR limits")
        end = time.monotonic() + (deadline - self.now())
        with self._cv:
            self._seq += 1
            entry = _Entry(
                profile, priority, deadline, image, time.monotonic(), self._seq
            )
            if self._remaining(end, deadline) <= 0:
                raise WorkerError("deadline", "Deadline elapsed")
            if not self._ready(profile):
                raise WorkerError("unavailable", "Model is not ready")
            self._queue.append(entry)
            try:
                if self._next() is not entry and (
                    len(self._queue) > self._max_queued
                    or sum(len(e.image) for e in self._queue) > self._max_bytes
                ):
                    raise WorkerError("overloaded", "Execution queue is full")
                while True:
                    remain = self._remaining(end, deadline)
                    if remain <= 0:
                        raise WorkerError("deadline", "Deadline elapsed while waiting")
                    if self._closed or self._failures[profile] >= 3:
                        raise WorkerError("unavailable", "Model is not ready")
                    if self._next() is entry:
                        self._running[profile] += 1
                        break
                    self._cv.wait(min(remain, 0.1))
            finally:
                self._queue.remove(entry)
                self._cv.notify_all()
        started = time.monotonic()
        technical = success = False
        try:
            if p["kind"] == "delay":
                self._delay(p["delay_seconds"], end, deadline)
                result = {"text": "test", "words": []}
            else:
                result = self._ocr(p["language"], image, end, deadline)
            if self._remaining(end, deadline) <= 0:
                raise WorkerError("deadline", "Execution exceeded deadline")
            success = True
            return result
        except WorkerError as exc:
            technical = exc.code == "technical"
            raise
        finally:
            with self._cv:
                if success:
                    self._estimate[profile] = 0.7 * self._estimate[profile] + 0.3 * (
                        time.monotonic() - started
                    )
                    self._failures[profile] = 0
                elif technical:
                    self._failures[profile] += 1
                    self._retry_after[profile] = (
                        time.monotonic() + 2 ** self._failures[profile]
                    )
                self._running[profile] -= 1
                self._cv.notify_all()

    def _remaining(self, end, deadline):
        return min(end - time.monotonic(), deadline - self.now())

    def _delay(self, duration, end, deadline):
        finish = time.monotonic() + duration
        with self._cv:
            while time.monotonic() < finish:
                if self._closed:
                    raise WorkerError("technical", "Worker closed")
                remaining = self._remaining(end, deadline)
                if remaining <= 0:
                    raise WorkerError("deadline", "Execution exceeded deadline")
                self._cv.wait(min(finish - time.monotonic(), remaining, 0.1))

    def _ocr(self, lang, image, end, deadline):
        with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
            inp.write(image)
            inp.seek(0)
            try:
                child = subprocess.Popen(
                    [self._tesseract, "stdin", "stdout", "-l", lang, "tsv"],
                    stdin=inp,
                    stdout=out,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                    env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                )
            except OSError as exc:
                raise WorkerError("technical", "Could not start OCR") from exc
            try:
                while child.poll() is None:
                    if self._closed:
                        raise WorkerError("technical", "Worker closed")
                    remaining = self._remaining(end, deadline)
                    if remaining <= 0:
                        raise WorkerError("deadline", "OCR exceeded deadline")
                    if os.fstat(out.fileno()).st_size > 1_048_576:
                        raise WorkerError("invalid_input", "OCR output exceeded 1 MiB")
                    try:
                        child.wait(timeout=min(remaining, 0.03))
                    except subprocess.TimeoutExpired:
                        pass
                if child.returncode != 0:
                    code = "invalid_input" if child.returncode > 0 else "technical"
                    raise WorkerError(code, "OCR could not read or process image")
                out.seek(0)
                data = out.read(1_048_577)
                if len(data) > 1_048_576:
                    raise WorkerError("invalid_input", "OCR output exceeded 1 MiB")
            finally:
                if child.poll() is None:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    child.wait()
        rows = csv.DictReader(
            io.StringIO(data.decode("utf-8", errors="replace")),
            delimiter="\t",
            quoting=csv.QUOTE_NONE,
        )
        words = []
        try:
            for r in rows:
                if r.get("level") == "5" and r.get("text", "").strip():
                    words.append(
                        dict(
                            text=r["text"],
                            confidence=float(r["conf"]),
                            left=int(r["left"]),
                            top=int(r["top"]),
                            width=int(r["width"]),
                            height=int(r["height"]),
                        )
                    )
        except (TypeError, ValueError, KeyError) as exc:
            raise WorkerError("technical", "Malformed OCR adapter output") from exc
        return {"text": " ".join(w["text"] for w in words), "words": words}

    def status(self):
        with self._cv:
            return {
                k: {
                    "ready": bool(self._ready(k)),
                    "running": self._running[k],
                    "queued": sum(e.profile == k for e in self._queue),
                    "service_seconds": self._estimate[k],
                    "parallelism": p["parallelism"],
                    "estimate_seconds": self._estimate[k]
                    * (
                        1
                        + (self._running[k] + sum(e.profile == k for e in self._queue))
                        / p["parallelism"]
                    ),
                    "technical_failures": self._failures[k],
                }
                for k, p in self.profiles.items()
            }

    def close(self):
        with self._cv:
            self._closed = True
            self._cv.notify_all()
            while any(self._running.values()):
                self._cv.wait()
