import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from distributededge.store import Conflict, Full, Store


def job(**changed):
    return {
        "id": "j01",
        "profile": "ocr:v1",
        "priority": 1,
        "deadline": 15,
        "image": "YQ==",
        **changed,
    }


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "my.db"

    def test_owner_scoped_idempotence_after_restart(self):
        store = Store(self.path, 10_000, 20)
        first, created = store.submit("app", job(), 1)
        self.assertTrue(created)
        self.assertEqual(first["accepted_at"], 1)
        store.close()
        store = Store(self.path, 10_000, 20)
        self.addCleanup(store.close)
        second, created = store.submit("app", job(deadline=15.0), 2)
        self.assertFalse(created)
        self.assertEqual(first, second)
        with self.assertRaises(Conflict):
            store.submit("app", job(deadline=16), 2)
        self.assertIsNone(store.get("other", "j01", 2))
        self.assertTrue(store.submit("other", job(), 2)[1])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_expiry_retry_budget_and_input_disposal(self):
        store = Store(self.path, 10_000, 20)
        store.submit("app", job(), 1)
        self.assertEqual(store.start("app", "j01", "A", 2, 2)["attempts"], 1)
        store.close()
        store = Store(self.path, 10_000, 20)
        store.restore(4, 2)
        queued = store.ready(4)[0]
        self.assertEqual((queued["deadline"], queued["attempts"]), (15, 1))
        self.assertEqual(store.start("app", "j01", "B", 5, 2)["attempts"], 2)
        store.restore(5, 2)
        self.assertEqual(store.get("app", "j01", 5)["state"], "running")
        store.retry("app", "j01", 5, "uncertain", attempt=1)
        self.assertEqual(store.get("app", "j01", 5)["state"], "running")
        store.close()
        store = Store(self.path, 10_000, 20)
        self.addCleanup(store.close)
        store.restore(6, 2)
        failed = store.get("app", "j01", 6)
        self.assertEqual(failed["state"], "failed")
        self.assertNotIn("image", failed)
        self.assertEqual(store.ready(6), [])

    def test_late_result_is_not_success_after_expiry(self):
        store = Store(self.path, 10_000, 20)
        self.addCleanup(store.close)
        store.submit("app", job(), 1)
        store.start("app", "j01", "A", 2, 1)
        item = store.finish("app", "j01", 15, result={"text": "test"})
        self.assertEqual(item["state"], "expired")
        self.assertNotIn("image", item)
        self.assertIsNone(item["result"])

    def test_result_stays_available_until_retention_then_id_can_be_reused(self):
        store = Store(self.path, 10_000, 20)
        self.addCleanup(store.close)
        store.submit("app", job(), 1)
        store.start("app", "j01", "A", 2, 1)
        store.finish("app", "j01", 5, result={"text": "answer"})
        item = store.get("app", "j01", 24)
        self.assertEqual(item["state"], "succeeded")
        self.assertEqual(item["result"], {"text": "answer"})
        self.assertNotIn("image", item)
        self.assertIsNone(store.get("app", "j01", 25))
        self.assertTrue(store.submit("app", job(deadline=40), 26)[1])

    def test_storage_never_evicts_accepted_jobs(self):
        store = Store(self.path, 1100, 20, max_jobs=2)
        self.addCleanup(store.close)
        store.submit("app", job(id="one"), 1)
        store.submit("app", job(id="two"), 1)
        with self.assertRaises(Full):
            store.submit("app", job(id="three"), 1)
        store.start("app", "one", "A", 2, 1)
        record = store.finish("app", "one", 3, result={"text": "A" * 1000})
        self.assertEqual(record["error"], "storage_full")
        self.assertEqual(store.get("app", "two", 3)["state"], "queued")
        self.assertLessEqual(store.counts()["bytes"], 1100)

    def test_reject_is_not_an_execution_and_clock_detects_late_disk_write(self):
        store = Store(self.path, 10_000, 20)
        self.addCleanup(store.close)
        store.submit("app", job(deadline=9), 1)
        store.start("app", "j01", "A", 2, 1)
        store.reject("app", "j01", 3, "overloaded", attempt=1)
        self.assertEqual(store.get("app", "j01", 3)["attempts"], 0)
        self.assertEqual(store.start("app", "j01", "B", 4, 1)["attempts"], 1)
        record = store.finish("app", "j01", 8.9, result={"x": 1}, clock=lambda: 9.1)
        self.assertEqual(record["state"], "expired")
        self.assertIsNone(store.get("app", "j01", 10)["result"])

    def test_supports_queue_failure_but_not_queue_success(self):
        store = Store(self.path, 10_000, 20)
        self.addCleanup(store.close)
        store.submit("app", job(), 1)
        self.assertEqual(
            store.finish("app", "j01", 2, result={"x": 1})["state"], "queued"
        )
        self.assertEqual(
            store.finish("app", "j01", 2, error="unavailable", attempt=1)["state"],
            "queued",
        )
        failed = store.finish("app", "j01", 2, error="unavailable")
        self.assertEqual((failed["state"], failed["attempts"]), ("failed", 0))
        self.assertNotIn("image", failed)

    def test_concurrent_replays_have_a_single_durable_accept(self):
        store = Store(self.path, 100_000, 20)
        self.addCleanup(store.close)
        with ThreadPoolExecutor(max_workers=8) as pool:
            calls = list(pool.map(lambda _: store.submit("app", job(), 1), range(32)))
        self.assertEqual(sum(created for _, created in calls), 1)
        self.assertEqual(store.counts()["jobs"], 1)


if __name__ == "__main__":
    unittest.main()
