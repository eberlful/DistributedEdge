"""Locally durable, bounded storage for one appliance's accepted OCR jobs."""

import hashlib
import json
import math
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path


class Conflict(ValueError):
    """The owner reused a retained ID with different job contents."""


class Full(RuntimeError):
    """The store cannot admit a job without exceeding its configured budget."""


TERMINAL = frozenset({"succeeded", "failed", "expired"})
ACTIVE_SQL = "('queued','running')"
REQUEST_FIELDS = ("id", "profile", "priority", "deadline", "image")
MAX_ERROR = 128
# Metadata counts against the configured payload budget too. The SQLite file
# may additionally contain headers, indexes and reusable pages.
METADATA_BYTES = 512


def _json(value):
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


class Store:
    def __init__(
        self, path, max_bytes: int, retention_seconds: float, max_jobs: int = 10000
    ):
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("max_bytes must be a positive integer")
        if type(max_jobs) is not int or max_jobs < 1:
            raise ValueError("max_jobs must be a positive integer")
        if not math.isfinite(retention_seconds) or retention_seconds <= 0:
            raise ValueError("retention_seconds must be finite and positive")
        self.max_bytes = max_bytes
        self.max_jobs = max_jobs
        self.retention_seconds = retention_seconds
        self._lock = threading.RLock()
        self._restored = False
        if os.fspath(path) != ":memory:":
            path = Path(path)
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            # Making the file before SQLite creates it prevents a permissive
            # process umask from exposing OCR inputs or outputs.
            fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            os.close(fd)
            os.chmod(path, 0o600)
        self._db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        try:
            self._db.execute("PRAGMA journal_mode=DELETE")
            self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("PRAGMA secure_delete=ON")
            self._db.executescript(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    owner TEXT NOT NULL, id TEXT NOT NULL, profile TEXT NOT NULL,
                    priority INTEGER NOT NULL, deadline REAL NOT NULL, image TEXT,
                    accepted_at REAL NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL,
                    result TEXT, error TEXT, completed_at REAL, executor TEXT,
                    fingerprint TEXT NOT NULL, reserved INTEGER NOT NULL, bytes INTEGER NOT NULL,
                    PRIMARY KEY(owner,id)
                );
                CREATE INDEX IF NOT EXISTS jobs_state_deadline ON jobs(state,deadline);
                CREATE INDEX IF NOT EXISTS jobs_completed ON jobs(completed_at);
                """
            )
        except BaseException:
            self._db.close()
            raise

    @contextmanager
    def _transaction(self):
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                yield self._db
                self._db.commit()
            except BaseException:
                self._db.rollback()
                raise

    @staticmethod
    def _record(row):
        if row is None:
            return None
        record = dict(row)
        for key in ("bytes", "reserved", "fingerprint"):
            del record[key]
        if record["image"] is None:
            del record["image"]
        if record["result"] is not None:
            record["result"] = json.loads(record["result"])
        return record

    @staticmethod
    def _row(db, owner, job_id):
        return db.execute(
            "SELECT * FROM jobs WHERE owner=? AND id=?", (owner, job_id)
        ).fetchone()

    @staticmethod
    def _usage(db):
        return db.execute(
            "SELECT COUNT(*), COALESCE(SUM(bytes),0) FROM jobs"
        ).fetchone()

    def _maintain(self, db, now):
        db.execute(
            "DELETE FROM jobs WHERE completed_at <= ?",
            (now - self.retention_seconds,),
        )
        self._expire(db, now)

    @staticmethod
    def _expire(db, now):
        db.execute(
            f"""UPDATE jobs SET state='expired', image=NULL, result=NULL,
                error='deadline_exceeded', completed_at=?, bytes=reserved
                WHERE state IN {ACTIVE_SQL} AND deadline <= ?""",
            (now, now),
        )

    def submit(self, owner: str, submission: dict, now: float):
        request = {key: submission[key] for key in REQUEST_FIELDS}
        job_id = request["id"]
        request["deadline"] = float(request["deadline"])
        payload = _json(request).encode()
        # NFC normalization would conflate distinct application identities;
        # IDs/profile and already checked image bytes are compared as supplied.
        fingerprint = hashlib.sha256(payload).hexdigest()
        image = request["image"]
        # Storage accounting is intentionally on the encoded bytes actually
        # written, not the smaller decoded image.
        reserve = METADATA_BYTES + sum(
            len(value.encode("utf-8")) for value in (owner, job_id, request["profile"])
        )
        with self._transaction() as db:
            self._maintain(db, now)
            current = self._row(db, owner, job_id)
            if current is not None:
                if current["fingerprint"] != fingerprint:
                    raise Conflict("job_id_conflict")
                return self._record(current), False
            expired = now >= request["deadline"]
            if expired:
                image = None
            size = reserve + (len(image.encode("utf-8")) if image is not None else 0)
            count, used = self._usage(db)
            if count >= self.max_jobs or used + size > self.max_bytes:
                raise Full("storage_full")
            db.execute(
                """INSERT INTO jobs
                    (owner,id,profile,priority,deadline,image,accepted_at,state,attempts,
                     result,error,completed_at,executor,fingerprint,reserved,bytes)
                    VALUES (?,?,?,?,?,?,?,?,0,NULL,?,?,NULL,?,?,?)""",
                (
                    owner,
                    job_id,
                    request["profile"],
                    request["priority"],
                    request["deadline"],
                    image,
                    now,
                    "expired" if expired else "queued",
                    "deadline_exceeded" if expired else None,
                    now if expired else None,
                    fingerprint,
                    reserve,
                    size,
                ),
            )
            return self._record(self._row(db, owner, job_id)), True

    def get(self, owner, job_id, now):
        with self._transaction() as db:
            self._maintain(db, now)
            return self._record(self._row(db, owner, job_id))

    def ready(self, now):
        with self._transaction() as db:
            self._maintain(db, now)
            return [
                self._record(row)
                for row in db.execute(
                    "SELECT * FROM jobs WHERE state='queued' ORDER BY accepted_at,rowid"
                )
            ]

    def start(self, owner, job_id, executor, now, max_attempts):
        with self._transaction() as db:
            self._maintain(db, now)
            row = self._row(db, owner, job_id)
            if row is None or row["state"] != "queued":
                return None
            if row["attempts"] >= max_attempts:
                db.execute(
                    """UPDATE jobs SET state='failed', completed_at=?, image=NULL,
                    error='technical_error', bytes=reserved WHERE owner=? AND id=?""",
                    (now, owner, job_id),
                )
                return None
            db.execute(
                """UPDATE jobs SET state='running', attempts=attempts+1,
                executor=?, error=NULL WHERE owner=? AND id=?""",
                (executor, owner, job_id),
            )
            return self._record(self._row(db, owner, job_id))

    def retry(self, owner, job_id, now, error, *, attempt=None):
        with self._transaction() as db:
            self._maintain(db, now)
            row = self._row(db, owner, job_id)
            if row is None or row["state"] != "running":
                return
            if attempt is not None and row["attempts"] != attempt:
                return
            db.execute(
                """UPDATE jobs SET state='queued', executor=NULL, error=?
                WHERE owner=? AND id=?""",
                (str(error)[:MAX_ERROR], owner, job_id),
            )

    def reject(self, owner, job_id, now, error, *, attempt=None):
        """Undo an attempt only when the executor explicitly refused admission."""
        with self._transaction() as db:
            row = self._row(db, owner, job_id)
            if row is None or row["state"] != "running":
                self._maintain(db, now)
                return
            if attempt is not None and row["attempts"] != attempt:
                self._maintain(db, now)
                return
            db.execute(
                """UPDATE jobs SET state='queued', attempts=attempts-1, executor=NULL,
                error=? WHERE owner=? AND id=?""",
                (str(error)[:MAX_ERROR], owner, job_id),
            )
            self._maintain(db, now)

    def finish(
        self, owner, job_id, now, *, result=None, error=None, attempt=None, clock=None
    ):
        """Commit a result; optionally recheck time after the durable write.

        The clock can bound visibility through this Store, not certify
        hard real-time commit latency or recover a timestamp from torn hardware.
        """
        with self._lock:
            record, wrote_success = self._finish(
                owner, job_id, now, result=result, error=error, attempt=attempt
            )
            if clock is None or not wrote_success:
                return record
            committed = clock()
            if committed < record["deadline"]:
                return record
            with self._transaction() as db:
                db.execute(
                    """UPDATE jobs SET state='expired', result=NULL,
                    error='deadline_exceeded', completed_at=?, bytes=reserved
                    WHERE owner=? AND id=? AND state='succeeded' AND completed_at=?""",
                    (committed, owner, job_id, now),
                )
                return self._record(self._row(db, owner, job_id))

    def _finish(self, owner, job_id, now, *, result=None, error=None, attempt=None):
        with self._transaction() as db:
            self._maintain(db, now)
            row = self._row(db, owner, job_id)
            if row is None:
                return None, False
            if row["state"] != "running" and not (
                row["state"] == "queued" and error is not None and attempt is None
            ):
                return self._record(row), False
            if attempt is not None and row["attempts"] != attempt:
                return self._record(row), False
            output, size = None, row["reserved"]
            if error is None and not isinstance(result, dict):
                error = "technical_error"
            if error is None:
                try:
                    output = _json(result)
                except (TypeError, ValueError):
                    error = "technical_error"
                else:
                    _, used = self._usage(db)
                    output_size = len(output.encode("utf-8"))
                    if used - row["bytes"] + size + output_size > self.max_bytes:
                        # Keep the accepted ID and original retention promise.
                        # Never evict another job/result to make room.
                        output, error = None, "storage_full"
                    else:
                        size += output_size
            ok = error is None
            db.execute(
                """UPDATE jobs SET state=?, result=?, error=?, image=NULL,
                completed_at=?, bytes=? WHERE owner=? AND id=?""",
                (
                    "succeeded" if ok else "failed",
                    output,
                    None if ok else str(error)[:MAX_ERROR],
                    now,
                    size,
                    owner,
                    job_id,
                ),
            )
            return self._record(self._row(db, owner, job_id)), ok

    def restore(self, now, max_attempts):
        """Recover interrupted jobs once after the local time source is plausible."""
        with self._lock:
            if self._restored:
                return
            with self._transaction() as db:
                self._maintain(db, now)
                db.execute(
                    """UPDATE jobs SET state='failed', image=NULL, error='technical_error',
                    completed_at=?, bytes=reserved WHERE state='running' AND attempts >= ?""",
                    (now, max_attempts),
                )
                db.execute(
                    """UPDATE jobs SET state='queued', executor=NULL, error='uncertain'
                    WHERE state='running'""",
                )
            self._restored = True

    def pending_usage(self):
        with self._lock:
            rows = self._db.execute(
                "SELECT COUNT(*), COALESCE(SUM(LENGTH(image)), 0) FROM jobs WHERE state='queued'"
            ).fetchone()
            return tuple(rows)

    def counts(self):
        with self._lock:
            result = dict.fromkeys(("queued", "running", *sorted(TERMINAL)), 0)
            result.update(
                dict(
                    self._db.execute("SELECT state, COUNT(*) FROM jobs GROUP BY state")
                )
            )
            result["jobs"], result["bytes"] = self._usage(self._db)
            return result

    def close(self):
        with self._lock:
            self._db.close()
