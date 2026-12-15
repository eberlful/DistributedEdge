import subprocess
import unittest
from unittest.mock import patch

from distributededge.clock import Clock, _chrony_tracking


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.wall = 1000
        self.tick = 10

    def advance(self, seconds):
        self.wall += seconds
        self.tick += seconds

    def clock(self, **kw):
        return Clock(
            kw,
            wall=lambda: self.wall,
            monotonic=lambda: self.tick,
            sync_probe=lambda: self.sync,
        )

    def test_require_sync_and_recover_after_jump(self):
        self.sync = False
        clock = self.clock()
        self.assertFalse(clock.ready())
        self.sync = True
        self.advance(2)
        self.assertFalse(clock.ready())
        self.advance(2)
        self.assertTrue(clock.ready())
        self.advance(1)
        self.wall -= 4
        self.assertEqual(clock.status()["reason"], "clock_jump")
        self.advance(2)
        self.assertFalse(clock.ready())
        self.advance(2)
        self.assertTrue(clock.ready())
        self.sync = False
        self.advance(2)
        self.assertFalse(clock.ready())

    def test_trust_local_is_immediate_but_detects_jump(self):
        clock = self.clock(trust_local=True)
        self.assertEqual(clock.status()["mode"], "trust_local")
        self.assertTrue(clock.ready())
        self.wall += 2
        self.assertFalse(clock.ready())
        self.advance(2)
        self.assertTrue(clock.ready())

    def test_expired_evidence_requires_a_fresh_streak(self):
        self.sync = True
        clock = self.clock(max_staleness_seconds=4)
        self.assertFalse(clock.ready())
        self.advance(2)
        self.assertTrue(clock.ready())
        self.advance(5)
        self.assertFalse(clock.ready())

    def test_chrony_requires_plausible_normal_tracking(self):
        payload = (
            "Stratum: 2\nLeap status: Normal\n"
            "System time: 0.001 seconds slow\nLast offset: -0.01 seconds\n"
            "Root dispersion: 0.02 seconds\n"
            "Ref time (UTC): Thu Jan 01 00:01:40 1970\n"
        )
        with patch(
            "subprocess.run",
            return_value=subprocess.CompletedProcess(
                [],
                0,
                stdout=payload,
            ),
        ):
            self.assertTrue(_chrony_tracking(0.5, 120, 0.1, 25))
            self.assertFalse(_chrony_tracking(0.5, 130, 0.1, 25))
            self.assertFalse(_chrony_tracking(0.5, 120, 0.001, 25))

    def test_cannot_reopen_on_probe_spanning_a_wall_jump(self):
        def probe():
            self.wall += 5
            return True

        clock = Clock(
            {"stable_samples": 1},
            wall=lambda: self.wall,
            monotonic=lambda: self.tick,
            sync_probe=probe,
        )
        self.assertEqual(clock.status()["reason"], "clock_jump")
