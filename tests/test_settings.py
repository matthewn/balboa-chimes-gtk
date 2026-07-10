"""
Settings defaults and quiet-hours logic (ports QuietHoursTest).
"""

import unittest
from datetime import time

from tests.support import fresh_settings


class DefaultsTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_defaults_match_android(self):
        self.assertTrue(self.s.enabled)
        self.assertTrue(self.s.play_top)
        self.assertTrue(self.s.play_hour_toll)
        self.assertTrue(self.s.play_half)
        self.assertTrue(self.s.play_quarter)
        self.assertTrue(self.s.quiet_enabled)
        self.assertEqual(self.s.quiet_start_min, 22 * 60)
        self.assertEqual(self.s.quiet_end_min, 7 * 60)
        self.assertFalse(self.s.only_at_home)
        self.assertEqual(self.s.home_ssid, 'my-home-network')

    def test_roundtrip(self):
        self.s.enabled = False
        self.assertFalse(self.s.enabled)
        self.s.home_ssid = 'cafe'
        self.assertEqual(self.s.home_ssid, 'cafe')
        self.s.quiet_start_min = 90
        self.assertEqual(self.s.quiet_start_min, 90)


class QuietHoursTest(unittest.TestCase):
    def setUp(self):
        self.s = fresh_settings()

    def test_wrapping_default_window(self):
        # 22:00 -> 07:00
        self.assertTrue(self.s.is_in_quiet_hours(time(23, 0)))
        self.assertTrue(self.s.is_in_quiet_hours(time(3, 0)))
        self.assertTrue(self.s.is_in_quiet_hours(time(22, 0)))   # inclusive start
        self.assertFalse(self.s.is_in_quiet_hours(time(7, 0)))   # exclusive end
        self.assertFalse(self.s.is_in_quiet_hours(time(12, 0)))

    def test_same_day_window(self):
        self.s.quiet_start_min = 9 * 60
        self.s.quiet_end_min = 17 * 60
        self.assertTrue(self.s.is_in_quiet_hours(time(12, 0)))
        self.assertFalse(self.s.is_in_quiet_hours(time(8, 0)))
        self.assertFalse(self.s.is_in_quiet_hours(time(17, 0)))  # exclusive end

    def test_empty_range_is_never_quiet(self):
        self.s.quiet_start_min = 600
        self.s.quiet_end_min = 600
        self.assertFalse(self.s.is_in_quiet_hours(time(10, 0)))

    def test_disabled_is_never_quiet(self):
        self.s.quiet_enabled = False
        self.assertFalse(self.s.is_in_quiet_hours(time(23, 0)))


if __name__ == '__main__':
    unittest.main()
