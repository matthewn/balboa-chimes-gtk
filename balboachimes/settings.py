"""
Thin wrapper over Gio.Settings — the GNOME analog of Android's Settings.kt.

One GSettings schema (net.mahnamahna.BalboaChimes) is the shared source of
truth for the app, the timer's fire.py, and the Shell extension. This class
exposes the keys as plain Python properties and passes through the
``changed`` signal so the UI can react live.

Quiet times are minutes-since-midnight (0..1439), just like the Android app,
so is_in_quiet_hours() ports the wrap-around logic verbatim.
"""

from __future__ import annotations

import gi

gi.require_version('Gio', '2.0')
from gi.repository import Gio  # noqa: E402

from . import APP_ID


class Settings:
    def __init__(self, backend: Gio.Settings | None = None):
        # Gio.Settings raises if the schema isn't installed; that's the right
        # failure mode — every entry point needs the compiled schema present.
        self._s = backend or Gio.Settings.new(APP_ID)

    # --- raw signal passthrough ------------------------------------------
    def connect_changed(self, callback):
        """
        callback(settings, key) fired on any key change. Returns handler id.
        """
        return self._s.connect('changed', lambda _s, key: callback(self, key))

    def bind(self, key: str, obj, prop: str,
             flags: Gio.SettingsBindFlags = Gio.SettingsBindFlags.DEFAULT):
        """
        Two-way bind a GSettings key to a widget property.
        """
        self._s.bind(key, obj, prop, flags)

    @property
    def gsettings(self) -> Gio.Settings:
        return self._s

    # --- master ----------------------------------------------------------
    @property
    def enabled(self) -> bool:
        return self._s.get_boolean('enabled')

    @enabled.setter
    def enabled(self, value: bool):
        self._s.set_boolean('enabled', value)

    # --- per-clip toggles ------------------------------------------------
    @property
    def play_top(self) -> bool:
        return self._s.get_boolean('top-of-hour')

    @play_top.setter
    def play_top(self, value: bool):
        self._s.set_boolean('top-of-hour', value)

    @property
    def play_hour_toll(self) -> bool:
        return self._s.get_boolean('hour-toll')

    @play_hour_toll.setter
    def play_hour_toll(self, value: bool):
        self._s.set_boolean('hour-toll', value)

    @property
    def play_half(self) -> bool:
        return self._s.get_boolean('half-hour')

    @play_half.setter
    def play_half(self, value: bool):
        self._s.set_boolean('half-hour', value)

    @property
    def play_quarter(self) -> bool:
        return self._s.get_boolean('quarter-hours')

    @play_quarter.setter
    def play_quarter(self, value: bool):
        self._s.set_boolean('quarter-hours', value)

    # --- quiet hours -----------------------------------------------------
    @property
    def quiet_enabled(self) -> bool:
        return self._s.get_boolean('quiet-enabled')

    @quiet_enabled.setter
    def quiet_enabled(self, value: bool):
        self._s.set_boolean('quiet-enabled', value)

    @property
    def quiet_start_min(self) -> int:
        return self._s.get_int('quiet-start')

    @quiet_start_min.setter
    def quiet_start_min(self, value: int):
        self._s.set_int('quiet-start', value)

    @property
    def quiet_end_min(self) -> int:
        return self._s.get_int('quiet-end')

    @quiet_end_min.setter
    def quiet_end_min(self, value: int):
        self._s.set_int('quiet-end', value)

    # --- home Wi-Fi gate -------------------------------------------------
    @property
    def only_at_home(self) -> bool:
        return self._s.get_boolean('only-at-home')

    @only_at_home.setter
    def only_at_home(self, value: bool):
        self._s.set_boolean('only-at-home', value)

    @property
    def home_ssid(self) -> str:
        return self._s.get_string('home-ssid')

    @home_ssid.setter
    def home_ssid(self, value: str):
        self._s.set_string('home-ssid', value)

    # --- derived ---------------------------------------------------------
    def is_in_quiet_hours(self, now) -> bool:
        """
        Is datetime/time ``now`` inside the quiet window?

        Ports Settings.kt.isInQuietHours: handles both same-day and
        midnight-wrapping ranges; an empty (start == end) range is never quiet.
        """
        if not self.quiet_enabled:
            return False
        now_min = now.hour * 60 + now.minute
        start = self.quiet_start_min
        end = self.quiet_end_min
        if start == end:
            return False
        if start < end:
            return start <= now_min < end
        return now_min >= start or now_min < end
