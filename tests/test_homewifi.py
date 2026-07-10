"""
nmcli SSID parsing and fallback (loosely ports SsidCleanTest).
"""

import subprocess
import unittest
from unittest import mock

from balboachimes import homewifi


def _run_result(stdout):
    return subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout)


class NmcliParseTest(unittest.TestCase):
    def _ssid_from(self, stdout):
        with mock.patch.object(homewifi.shutil, 'which', return_value='/usr/bin/nmcli'), \
             mock.patch.object(homewifi.subprocess, 'run',
                               return_value=_run_result(stdout)):
            return homewifi._try_nmcli_ssid()

    def test_picks_active_network(self):
        out = 'no:OtherNet\nyes:HomeNet\nno:Guest\n'
        self.assertEqual(self._ssid_from(out), 'HomeNet')

    def test_no_active_returns_none(self):
        self.assertIsNone(self._ssid_from('no:OtherNet\nno:Guest\n'))

    def test_unescapes_colon_in_ssid(self):
        self.assertEqual(self._ssid_from('yes:My\\:Net\n'), 'My:Net')

    def test_blank_active_ssid_is_none(self):
        self.assertIsNone(self._ssid_from('yes:\n'))

    def test_no_nmcli_returns_none(self):
        with mock.patch.object(homewifi.shutil, 'which', return_value=None):
            self.assertIsNone(homewifi._try_nmcli_ssid())

    def test_subprocess_failure_returns_none(self):
        with mock.patch.object(homewifi.shutil, 'which', return_value='/usr/bin/nmcli'), \
             mock.patch.object(homewifi.subprocess, 'run',
                               side_effect=OSError('boom')):
            self.assertIsNone(homewifi._try_nmcli_ssid())


class CurrentSsidFallbackTest(unittest.TestCase):
    def test_falls_back_to_nmcli_when_nm_unavailable(self):
        with mock.patch.object(homewifi, '_try_nm_ssid', return_value=None), \
             mock.patch.object(homewifi, '_try_nmcli_ssid', return_value='HomeNet'):
            self.assertEqual(homewifi.current_ssid(), 'HomeNet')

    def test_prefers_nm_when_available(self):
        with mock.patch.object(homewifi, '_try_nm_ssid', return_value='ViaNM'), \
             mock.patch.object(homewifi, '_try_nmcli_ssid', return_value='ViaCli'):
            self.assertEqual(homewifi.current_ssid(), 'ViaNM')


if __name__ == '__main__':
    unittest.main()
