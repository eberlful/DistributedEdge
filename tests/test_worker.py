import os
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from distributededge.worker import Worker, WorkerError


def until(fn, timeout=1.5):
    stop = time.monotonic() + timeout
    while time.monotonic() < stop:
        if fn():
            return
        time.sleep(0.005)
    raise AssertionError("condition not reached")


class WorkerTests(unittest.TestCase):
    def make(self, profiles=None, **options):
        config = dict(max_running=1, max_queued=2, max_queue_bytes=8, aging_seconds=0.8)
        config.update(options)
        worker = Worker(
            profiles or {"p": {"kind": "delay", "delay_seconds": 0.15}}, **config
        )
        self.addCleanup(worker.close)
        return worker

    def test_priority_and_bounded_queue(self):
        w = self.make()
        done = []

        def submit(label, priority):
            w.run("p", priority, time.time() + 2, b"aa")
            done.append(label)

        jobs = []
        for label, priority, count in (("active", 1, 0), ("low", 0, 1), ("high", 2, 2)):
            thread = threading.Thread(target=submit, args=(label, priority))
            thread.start()
            jobs.append(thread)
            until(
                lambda expected=count: (
                    w.status()["p"]["running"] == 1
                    and w.status()["p"]["queued"] == expected
                )
            )
        with self.assertRaises(WorkerError) as err:
            w.run("p", 2, time.time() + 2, b"a")
        self.assertEqual(err.exception.code, "overloaded")
        for thread in jobs:
            thread.join(2)
        self.assertEqual(done, ["active", "high", "low"])

    def test_aging_and_independent_profiles(self):
        profiles = {
            "p": {"kind": "delay", "delay_seconds": 0.25},
            "other": {"kind": "delay", "delay_seconds": 0.03},
        }
        w = self.make(profiles, max_running=2, aging_seconds=0.035)
        done = []

        def run(profile, label, priority):
            w.run(profile, priority, time.time() + 2, b"")
            done.append(label)

        jobs = []
        for profile, label, priority in (("p", "active", 1), ("p", "old", 0)):
            t = threading.Thread(target=run, args=(profile, label, priority))
            t.start()
            jobs.append(t)
            until(lambda: w.status()["p"]["running"] == 1)
        until(lambda: w.status()["p"]["queued"] == 1)
        time.sleep(0.08)
        for profile, label, priority in (("p", "high", 2), ("other", "other", 2)):
            t = threading.Thread(target=run, args=(profile, label, priority))
            t.start()
            jobs.append(t)
        for t in jobs:
            t.join(3)
        self.assertEqual(done, ["other", "active", "old", "high"])

    def test_deadline_and_ocr_header_limits(self):
        w = self.make(
            {"p": {"kind": "delay", "delay_seconds": 3}, "ocr": {"kind": "ocr"}}
        )
        start = time.monotonic()
        with self.assertRaises(WorkerError) as err:
            w.run("p", 1, time.time() + 0.05, b"")
        self.assertEqual(err.exception.code, "deadline")
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual(w.status()["p"]["running"], 0)
        huge = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
            + struct.pack(">II", 20_000, 20_000)
            + b"\0" * 10
        )
        with self.assertRaises(WorkerError) as err:
            w.run("ocr", 1, time.time() + 1, huge)
        self.assertEqual(err.exception.code, "invalid_input")

    @unittest.skipUnless(
        shutil.which("convert") and shutil.which("tesseract"), "OCR tools unavailable"
    )
    def test_real_cpu_ocr(self):
        w = self.make({"ocr": {"kind": "ocr"}})
        if not w.status()["ocr"]["ready"]:
            self.skipTest("Tesseract English model unavailable")
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "sample.png")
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
                    path,
                ],
                check=True,
                timeout=5,
            )
            with open(path, "rb") as f:
                result = w.run("ocr", 1, time.time() + 4, f.read())
        self.assertIn("EDGE 123", result["text"])
        self.assertEqual(len(result["words"]), 2)
        self.assertGreater(result["words"][0]["width"], 0)


if __name__ == "__main__":
    unittest.main()
