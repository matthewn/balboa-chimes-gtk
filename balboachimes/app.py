"""
The settings UI — Adw.Application with a single preferences page.

Widgets bind directly to GSettings, so any change is immediately visible to
the timer's fire.py and the Shell extension (shared schema). The live status
line re-evaluates schedule.status_line() on every settings change, on a
periodic tick, and on NetworkManager state changes.
"""

from __future__ import annotations

from datetime import datetime

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, __version__, homewifi, player, schedule
from .settings import Settings


def _fmt_min(total: int) -> str:
    return datetime(2000, 1, 1, total // 60, total % 60).strftime('%-I:%M %p')


class TimeRow(Adw.ActionRow):
    """
    ActionRow whose suffix button opens an hour/minute picker popover.

    ``on_changed(minutes)`` fires when the user picks a new time.
    """

    def __init__(self, title: str, minutes: int, on_changed):
        super().__init__(title=title)
        self._on_changed = on_changed
        self._minutes = minutes

        self._button = Gtk.MenuButton(valign=Gtk.Align.CENTER)
        self._button.add_css_class('flat')
        self.add_suffix(self._button)
        self.set_activatable_widget(self._button)

        popover = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6,
                      margin_top=8, margin_bottom=8, margin_start=8, margin_end=8)
        self._hour = Gtk.SpinButton.new_with_range(0, 23, 1)
        self._hour.set_wrap(True)
        self._minute = Gtk.SpinButton.new_with_range(0, 59, 1)
        self._minute.set_wrap(True)
        self._minute.set_increments(5, 15)
        self._hour.set_value(minutes // 60)
        self._minute.set_value(minutes % 60)
        box.append(self._hour)
        box.append(Gtk.Label(label=':'))
        box.append(self._minute)
        popover.set_child(box)
        self._button.set_popover(popover)

        self._hour.connect('value-changed', self._changed)
        self._minute.connect('value-changed', self._changed)
        self._refresh_label()

    def _changed(self, _spin):
        self._minutes = int(self._hour.get_value()) * 60 + int(self._minute.get_value())
        self._refresh_label()
        self._on_changed(self._minutes)

    def _refresh_label(self):
        self._button.set_label(_fmt_min(self._minutes))

    def set_sensitive_row(self, sensitive: bool):
        self.set_sensitive(sensitive)


class ChimesWindow(Adw.ApplicationWindow):
    def __init__(self, app, settings: Settings):
        super().__init__(application=app, title='Balboa Chimes')
        self.settings = settings
        self._width = 460

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        toolbar.add_top_bar(header)

        menu = Gio.Menu()
        menu.append('About Balboa Chimes', 'app.about')
        header.pack_end(Gtk.MenuButton(icon_name='open-menu-symbolic',
                                       menu_model=menu, primary=True))

        self.banner = Adw.Banner(revealed=True)

        page = Adw.PreferencesPage()

        # --- Master + status ------------------------------------------
        main_group = Adw.PreferencesGroup()
        self.master_row = Adw.SwitchRow(title='Play chimes')
        settings.bind('enabled', self.master_row, 'active')
        main_group.add(self.master_row)
        page.add(main_group)

        # --- Which chimes ---------------------------------------------
        clips_group = Adw.PreferencesGroup(title='Chimes')
        expander = Adw.ExpanderRow(title='Which chimes to play')
        for title, key in (
            ('Play top-of-hour chimes', 'top-of-hour'),
            ('Toll the hour', 'hour-toll'),
            ('Play half hour chimes', 'half-hour'),
            ('Play quarter hour chimes', 'quarter-hours'),
        ):
            row = Adw.SwitchRow(title=title)
            settings.bind(key, row, 'active')
            expander.add_row(row)
        clips_group.add(expander)
        page.add(clips_group)

        # --- Quiet hours ----------------------------------------------
        quiet_group = Adw.PreferencesGroup(title='Quiet hours')
        self.quiet_row = Adw.SwitchRow(title='Quiet hours')
        settings.bind('quiet-enabled', self.quiet_row, 'active')
        quiet_group.add(self.quiet_row)

        self.quiet_start = TimeRow('Start time', settings.quiet_start_min,
                                   self._set_quiet_start)
        self.quiet_end = TimeRow('End time', settings.quiet_end_min,
                                 self._set_quiet_end)
        quiet_group.add(self.quiet_start)
        quiet_group.add(self.quiet_end)
        page.add(quiet_group)

        # --- Home Wi-Fi -----------------------------------------------
        home_group = Adw.PreferencesGroup(title='Home Wi-Fi')
        self.home_row = Adw.SwitchRow(title='Chime only when on home Wi-Fi')
        settings.bind('only-at-home', self.home_row, 'active')
        home_group.add(self.home_row)

        self.ssid_row = Adw.EntryRow(title='Home network name (SSID)')
        self.ssid_row.set_text(settings.home_ssid)
        self.ssid_row.connect('changed',
                              lambda r: self._set_home_ssid(r.get_text()))
        capture = Gtk.Button(icon_name='network-wireless-symbolic',
                             valign=Gtk.Align.CENTER,
                             tooltip_text='Use current network')
        capture.add_css_class('flat')
        capture.connect('clicked', self._capture_ssid)
        self.ssid_row.add_suffix(capture)
        home_group.add(self.ssid_row)

        if not homewifi.home_gating_usable():
            self.home_row.set_sensitive(False)
            self.home_row.set_subtitle('No Wi-Fi backend available')
        page.add(home_group)

        # --- Test button ----------------------------------------------
        test_group = Adw.PreferencesGroup()
        test_row = Adw.ActionRow(title='Play test chimes',
                                 subtitle='Noon strike — ignores all settings')
        self.test_button = Gtk.Button(label='Play', valign=Gtk.Align.CENTER)
        self.test_button.add_css_class('suggested-action')
        self.test_button.connect('clicked', self._toggle_test)
        test_row.add_suffix(self.test_button)
        test_button = self.test_button
        test_row.set_activatable_widget(test_button)
        test_group.add(test_row)
        page.add(test_group)

        # Banner sits between the header and the scrolling page.
        page.set_vexpand(True)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.append(self.banner)
        outer.append(page)
        toolbar.set_content(outer)
        self.set_content(toolbar)

        # Open tall enough to show every group without a scrollbar. Measure the
        # content's natural height at our fixed width rather than hardcoding a
        # number that would drift with theme/font changes. (The expander is
        # collapsed at open; expanding it may then scroll, which is fine.)
        _, nat_h, _, _ = toolbar.measure(Gtk.Orientation.VERTICAL, self._width)
        self.set_default_size(self._width, nat_h)

        self._player = player.ChimePlayer()
        self._test_playing = False

        # Live status wiring: settings change, periodic tick, NM state change.
        settings.connect_changed(lambda *_: self._refresh_status())
        self._nm_watch()
        GLib.timeout_add_seconds(30, self._tick)
        self._refresh_status()

    # --- quiet/ssid setters (int-minute + string keys) ---------------
    def _set_quiet_start(self, minutes: int):
        self.settings.quiet_start_min = minutes

    def _set_quiet_end(self, minutes: int):
        self.settings.quiet_end_min = minutes

    def _set_home_ssid(self, text: str):
        if self.settings.home_ssid != text:
            self.settings.home_ssid = text

    def _capture_ssid(self, _button):
        ssid = homewifi.current_ssid()
        if ssid:
            self.ssid_row.set_text(ssid)  # 'changed' handler persists it

    def _toggle_test(self, _button):
        # No notification in this port, so the button itself is the transport:
        # a red Stop while the test strike plays, back to Play when it ends.
        if self._test_playing:
            self._player.stop()          # stop() fires no on_done callback
            self._set_test_button_playing(False)
            return
        self._set_test_button_playing(True)
        self._player.play_sequence(
            player.noon_strike_sequence(),
            on_done=lambda: self._set_test_button_playing(False),
        )

    def _set_test_button_playing(self, playing: bool):
        self._test_playing = playing
        if playing:
            self.test_button.set_label('Stop')
            self.test_button.remove_css_class('suggested-action')
            self.test_button.add_css_class('destructive-action')
        else:
            self.test_button.set_label('Play')
            self.test_button.remove_css_class('destructive-action')
            self.test_button.add_css_class('suggested-action')

    # --- status line --------------------------------------------------
    def _tick(self) -> bool:
        self._refresh_status()
        return GLib.SOURCE_CONTINUE

    def _refresh_status(self):
        ssid = homewifi.current_ssid() if self.settings.only_at_home else None
        self.banner.set_title(
            schedule.status_line(datetime.now(), self.settings, ssid)
        )

    def _nm_watch(self):
        try:
            gi.require_version('NM', '1.0')
            from gi.repository import NM

            client = NM.Client.new(None)
            client.connect('notify::active-connections',
                           lambda *_: self._refresh_status())
            self._nm_client = client  # keep alive
        except Exception:
            pass


class BalboaChimesApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self._window = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        about = Gio.SimpleAction.new('about', None)
        about.connect('activate', self._on_about)
        self.add_action(about)

    def do_activate(self):
        if self._window is None:
            self._window = ChimesWindow(self, Settings())
        self._window.present()

    def _on_about(self, _action, _param):
        dialog = Adw.AboutDialog(
            application_name='Balboa Chimes',
            application_icon=APP_ID,
            version=__version__,
            developer_name='Matthew E. Newton',
            website='https://www.mahnamahna.net/balboa/',
            copyright='© 2026 Matthew E. Newton',
            license_type=Gtk.License.MIT_X11,
            comments=(
                'Balboa Chimes plays carillon-style chimes at times you '
                'specify. Its audio is a crude but serviceable recording of '
                'the chimes from the California Tower in Balboa Park in San '
                'Diego, California. Those chimes are produced by a Maas-Rowe '
                'carillon that has been in service since 1967.'
            ),
        )
        dialog.present(self._window)


def main(argv=None) -> int:
    import sys

    return BalboaChimesApp().run(argv if argv is not None else sys.argv)


if __name__ == '__main__':
    raise SystemExit(main())
