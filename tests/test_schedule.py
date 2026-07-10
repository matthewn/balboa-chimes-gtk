"""
Scheduling logic (ports NextQuarterHourTest, SequenceForTest,
NextScheduledChimeTest, plus the home-Wi-Fi gate and status strings).
"""

import unittest
from datetime import datetime

from balboachimes import schedule as S
from tests.support import fresh_settings


def dt(h, m, s=0):
    return datetime(2026, 7, 1, h, m, s)


class NextQuarterTest(unittest.TestCase):
    def test_advances_to_next_quarter(self):
        self.assertEqual(S.next_quarter(dt(10, 7)), dt(10, 15))
        self.assertEqual(S.next_quarter(dt(10, 0, 1)), dt(10, 15))
        self.assertEqual(S.next_quarter(dt(10, 44)), dt(10, 45))

    def test_exactly_on_quarter_advances(self):
        self.assertEqual(S.next_quarter(dt(10, 45, 0)), dt(11, 0))
        self.assertEqual(S.next_quarter(dt(10, 0, 0)), dt(10, 15))

    def test_rolls_over_hour_and_day(self):
        self.assertEqual(S.next_quarter(dt(23, 50)), datetime(2026, 7, 2, 0, 0))


class SequenceForTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_noon_is_top_plus_twelve_dings(self):
        seq = S.sequence_for(dt(12, 0), self.s)
        self.assertEqual(seq[0], S.TOP)
        self.assertEqual(seq.count(S.DING), 12)

    def test_midnight_is_twelve_dings(self):
        self.assertEqual(S.sequence_for(dt(0, 0), self.s).count(S.DING), 12)

    def test_one_pm_is_one_ding(self):
        self.assertEqual(S.sequence_for(dt(13, 0), self.s).count(S.DING), 1)

    def test_quarters_and_half(self):
        self.assertEqual(S.sequence_for(dt(10, 15), self.s), [S.QUARTER_PAST])
        self.assertEqual(S.sequence_for(dt(10, 30), self.s), [S.HALF_PAST])
        self.assertEqual(S.sequence_for(dt(10, 45), self.s), [S.QUARTER_TILL])

    def test_late_fire_rounds_back_to_its_quarter(self):
        # A timer waking a few minutes late still maps to its boundary.
        self.assertEqual(S.sequence_for(dt(10, 17), self.s), [S.QUARTER_PAST])
        self.assertEqual(S.sequence_for(dt(10, 3), self.s)[0], S.TOP)

    def test_toggles_off_produce_empty(self):
        self.s.play_top = False
        self.s.play_hour_toll = False
        self.assertEqual(S.sequence_for(dt(10, 0), self.s), [])
        self.s.play_quarter = False
        self.assertEqual(S.sequence_for(dt(10, 15), self.s), [])

    def test_top_only_no_toll(self):
        self.s.play_hour_toll = False
        self.assertEqual(S.sequence_for(dt(10, 0), self.s), [S.TOP])


class NextScheduledChimeTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_returns_next_playable_quarter(self):
        self.assertEqual(S.next_scheduled_chime(dt(10, 7), self.s), dt(10, 15))

    def test_skips_quiet_window(self):
        # At 21:50 the next quarter (22:00) is inside quiet hours; the next
        # playable one is 07:00 the following morning.
        nxt = S.next_scheduled_chime(dt(21, 50), self.s)
        self.assertEqual(nxt, datetime(2026, 7, 2, 7, 0))

    def test_all_clips_off_returns_none(self):
        self.s.play_top = self.s.play_hour_toll = False
        self.s.play_half = self.s.play_quarter = False
        self.assertIsNone(S.next_scheduled_chime(dt(10, 0), self.s))

    def test_quiet_all_day_returns_none(self):
        self.s.quiet_start_min = 0
        self.s.quiet_end_min = 1439
        # near-24h window: only 23:39..23:59 quarters escape, but with end=1439
        # (23:59) the whole day minus that minute is quiet -> the 23:45 quarter
        # is still quiet, so nothing plays within the horizon starting at 00:00.
        self.assertIsNone(S.next_scheduled_chime(dt(0, 0), self.s))


class HomeGateTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_gate_off_always_plays(self):
        self.assertTrue(S.should_play_home(self.s, None))
        self.assertTrue(S.should_play_home(self.s, 'anything'))

    def test_gate_on_matches_ssid(self):
        self.s.only_at_home = True
        self.s.home_ssid = 'cafe'
        self.assertTrue(S.should_play_home(self.s, 'cafe'))
        self.assertFalse(S.should_play_home(self.s, 'airport'))
        self.assertFalse(S.should_play_home(self.s, None))

    def test_gate_on_blank_ssid_never_plays(self):
        self.s.only_at_home = True
        self.s.home_ssid = '   '
        self.assertFalse(S.should_play_home(self.s, 'cafe'))


class EvaluateTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_plays_at_scheduled_minute(self):
        play, seq, reason = S.evaluate(dt(10, 0), self.s, None)
        self.assertTrue(play)
        self.assertEqual(seq[0], S.TOP)
        self.assertEqual(reason, '')

    def test_disabled(self):
        self.s.enabled = False
        play, seq, reason = S.evaluate(dt(10, 0), self.s, None)
        self.assertFalse(play)
        self.assertEqual(seq, [])
        self.assertEqual(reason, S.STATUS_OFF)

    def test_quiet(self):
        play, _, reason = S.evaluate(dt(23, 0), self.s, None)
        self.assertFalse(play)
        self.assertEqual(reason, S.STATUS_QUIET)

    def test_not_home(self):
        self.s.only_at_home = True
        self.s.home_ssid = 'cafe'
        play, _, reason = S.evaluate(dt(10, 0), self.s, 'airport')
        self.assertFalse(play)
        self.assertEqual(reason, S.STATUS_NOT_HOME)

    def test_no_clips(self):
        self.s.play_top = self.s.play_hour_toll = False
        play, _, reason = S.evaluate(dt(10, 0), self.s, None)
        self.assertFalse(play)
        self.assertEqual(reason, S.STATUS_NO_CLIPS)

    def test_gate_order_quiet_before_home(self):
        # Quiet hours is checked before the home gate: even off-network, a
        # quiet-hours fire reports quiet, matching the Android gate order.
        self.s.only_at_home = True
        self.s.home_ssid = 'cafe'
        _, _, reason = S.evaluate(dt(23, 0), self.s, 'airport')
        self.assertEqual(reason, S.STATUS_QUIET)


class StatusLineTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_will_play_next(self):
        line = S.status_line(dt(10, 3), self.s, None)
        self.assertEqual(line, 'Chimes will play next at 10:15 AM')

    def test_off(self):
        self.s.enabled = False
        self.assertEqual(S.status_line(dt(10, 3), self.s, None), S.STATUS_OFF)

    def test_quiet(self):
        self.assertEqual(S.status_line(dt(23, 0), self.s, None), S.STATUS_QUIET)


if __name__ == '__main__':
    unittest.main()
