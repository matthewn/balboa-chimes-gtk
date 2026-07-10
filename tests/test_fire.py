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

    def test_slightly_late_still_plays(self):
        # 4 minutes past the quarter — within MAX_LATENESS_MIN.
        _, played = _run_at(datetime(2026, 7, 1, 10, 4))
        self.assertIsNotNone(played)

    def test_stale_replay_is_skipped(self):
        # 9 minutes off any boundary: a Persistent=true replay of a missed
        # quarter. Should skip rather than chime at the wrong moment.
        rc, played = _run_at(datetime(2026, 7, 1, 10, 9))
        self.assertEqual(rc, 0)
        self.assertIsNone(played)

    def test_just_before_next_quarter_plays(self):
        # 14 min past (== 1 min before next quarter) is within lateness of the
        # upcoming boundary and maps forward.
        _, played = _run_at(datetime(2026, 7, 1, 10, 14))
        self.assertIsNotNone(played)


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
