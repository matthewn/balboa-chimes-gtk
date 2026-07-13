"""
fire.py: the lateness guard and the play/skip decision.
"""

import unittest
from datetime import datetime
from unittest import mock

from tests.support import fresh_settings  # sets up GSettings env
from balboachimes import fire, player, homewifi


class _Recorder:
    def __init__(self):
        self.played = None

    def __call__(self, sequence):
        self.played = sequence


def _run_at(when, ssid=None):
    """
    Run fire.main with the clock pinned to ``when``; return what played.
    """
    rec = _Recorder()
    with mock.patch.object(fire, 'datetime') as fdt, \
         mock.patch.object(player, 'play_sequence_blocking', rec), \
         mock.patch.object(homewifi, 'current_ssid', return_value=ssid):
        fdt.now.return_value = when
        rc = fire.main()
    return rc, rec.played


class LatenessGuardTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_on_the_quarter_plays(self):
        _, played = _run_at(datetime(2026, 7, 1, 10, 0, 3))
        self.assertIsNotNone(played)

    def test_within_jitter_plays(self):
        # 1 minute past the quarter — process/scheduler jitter, still ours.
        _, played = _run_at(datetime(2026, 7, 1, 10, 1))
        self.assertIsNotNone(played)

    def test_a_few_minutes_late_is_skipped(self):
        # 4 minutes past the boundary is not jitter — a chime is a moment,
        # not a task to catch up on. Stay silent.
        rc, played = _run_at(datetime(2026, 7, 1, 10, 4))
        self.assertEqual(rc, 0)
        self.assertIsNone(played)

    def test_stale_replay_is_skipped(self):
        # 9 minutes off any boundary: a replay of a missed quarter. Skip.
        rc, played = _run_at(datetime(2026, 7, 1, 10, 9))
        self.assertEqual(rc, 0)
        self.assertIsNone(played)

    def test_late_replay_near_next_quarter_is_skipped(self):
        # 14 min past a quarter is a stale replay of that quarter, not an
        # early fire of the next one — a systemd timer never fires early, so
        # Persistent=true only ever replays late. Skip it. (Regression: this
        # used to chime the just-passed quarter when a laptop was opened at
        # e.g. :27, playing the :15 chimes 12 minutes late.)
        rc, played = _run_at(datetime(2026, 7, 1, 10, 14))
        self.assertEqual(rc, 0)
        self.assertIsNone(played)

    def test_reported_bug_open_at_27_does_not_chime(self):
        # Opening the laptop at :27 replayed the :15 fire. Must skip.
        rc, played = _run_at(datetime(2026, 7, 1, 16, 27))
        self.assertEqual(rc, 0)
        self.assertIsNone(played)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_disabled_does_not_play(self):
        self.s.enabled = False
        _, played = _run_at(datetime(2026, 7, 1, 10, 0))
        self.assertIsNone(played)

    def test_quiet_hours_does_not_play(self):
        _, played = _run_at(datetime(2026, 7, 1, 23, 0))
        self.assertIsNone(played)

    def test_not_home_does_not_play(self):
        self.s.only_at_home = True
        self.s.home_ssid = 'cafe'
        _, played = _run_at(datetime(2026, 7, 1, 10, 0), ssid='airport')
        self.assertIsNone(played)

    def test_home_match_plays(self):
        self.s.only_at_home = True
        self.s.home_ssid = 'cafe'
        _, played = _run_at(datetime(2026, 7, 1, 10, 0), ssid='cafe')
        self.assertIsNotNone(played)


if __name__ == '__main__':
    unittest.main()
