"""Fail-closed local time readiness using chrony, with an explicit pilot override."""

import ipaddress
import math
import os
import subprocess
import threading
import time
from datetime import datetime, timezone


def _chrony_tracking(timeout, wall, max_offset, max_staleness, host=None):
    command = ["chronyc", "-n"]
    if host:
        command.extend(("-h", host))
    command.append("tracking")
    output = subprocess.run(
        command,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=timeout,
        env={**os.environ, "LC_ALL": "C"},
    ).stdout
    fields = {}
    for line in output.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    if fields.get("Leap status") != "Normal":
        return False
    if not 1 <= int(fields["Stratum"]) < 16:
        return False
    offsets = [
        abs(float(fields[key].split()[0]))
        for key in ("System time", "Last offset", "Root dispersion")
    ]
    reference = (
        datetime.strptime(fields["Ref time (UTC)"], "%a %b %d %H:%M:%S %Y")
        .replace(tzinfo=timezone.utc)
        .timestamp()
    )
    return (
        all(math.isfinite(x) and x <= max_offset for x in offsets)
        and -max_offset <= wall - reference <= max_staleness
    )


class Clock:
    """Track synchronization and system-clock jumps without probing each request.

    Optional keyword probes enable deterministic testing of the same state machine.
    """

    def __init__(
        self, config, *, wall=time.time, monotonic=time.monotonic, sync_probe=None
    ):
        self._wall = wall
        self._monotonic = monotonic
        self._trusted = config.get("trust_local", False)
        if type(self._trusted) is not bool:
            raise ValueError("clock.trust_local must be a boolean")
        self._offset = self._positive(config, "max_offset_seconds", 0.25)
        self._interval = self._positive(config, "poll_seconds", 2)
        self._stale = self._positive(config, "max_staleness_seconds", 60)
        self._jump = self._positive(config, "max_jump_seconds", 0.5)
        self._timeout = self._positive(config, "probe_timeout_seconds", 0.75)
        if self._stale < self._interval:
            raise ValueError("clock.max_staleness_seconds must be >= poll_seconds")
        default = 1 if self._trusted else 2
        self._stable = config.get("stable_samples", default)
        if type(self._stable) is not int or self._stable < 1:
            raise ValueError("clock.stable_samples must be a positive integer")
        host = config.get("chrony_host")
        if host is not None:
            if not isinstance(host, str):
                raise ValueError(
                    "clock.chrony_host must be an IP of this IPC's chronyd"
                )
            host = str(ipaddress.ip_address(host))
        self._probe = sync_probe or (
            lambda: _chrony_tracking(
                self._timeout, self._wall(), self._offset, self._stale, host
            )
        )
        self._lock = threading.Lock()
        self._sample = None
        self._last_good = None
        self._attempt = None
        self._generation = 0
        self._active = False
        self._streak = 0
        self._reason = "awaiting_sync"

    @staticmethod
    def _positive(config, key, default):
        value = config.get(key, default)
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"clock.{key} must be a positive finite number")
        return float(value)

    def now(self):
        return self._wall()

    def ready(self):
        return self.status()["ready"]

    def status(self):
        with self._lock:
            tick = self._observe()
            due = self._attempt is None or tick - self._attempt >= self._interval
            if self._active or not due:
                return self._status()
            self._active = True
            self._attempt = tick
            generation = self._generation
        ok = False
        try:
            ok = self._trusted or bool(self._probe())
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            pass
        finally:
            with self._lock:
                current = self._observe()
                self._active = False
                if generation == self._generation:
                    ok = ok and current - tick <= self._stale
                    if ok:
                        self._streak += 1
                        self._last_good = tick
                        self._reason = (
                            None if self._streak >= self._stable else "awaiting_sync"
                        )
                    else:
                        self._streak = 0
                        self._last_good = None
                        self._reason = "unsynchronized"
        with self._lock:
            return self._status()

    def _observe(self):
        wall, tick = self._wall(), self._monotonic()
        previous = self._sample
        self._sample = (wall, tick)
        if previous is not None:
            old_wall, old_tick = previous
            if abs((wall - old_wall) - (tick - old_tick)) > self._jump:
                self._generation += 1
                self._streak = 0
                self._last_good = None
                self._attempt = tick
                self._reason = "clock_jump"
        if self._last_good is not None and tick - self._last_good > self._stale:
            self._streak = 0
            self._last_good = None
            self._reason = "stale"
        return tick

    def _status(self):
        return {
            "ready": self._reason is None,
            "reason": self._reason,
            "mode": "trust_local" if self._trusted else "chrony",
        }
