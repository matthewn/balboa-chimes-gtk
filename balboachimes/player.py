"""
GStreamer playback of a chime sequence, gapless.

A single ``playbin`` plays the whole sequence: on its ``about-to-finish``
signal we hand it the next clip's URI, so the pipeline never tears down its
audio session between clips. That's the desktop equivalent of the Android
app's setNextMediaPlayer chaining and avoids the audible drop-out (especially
over Bluetooth) of opening a new session per clip.

We don't duck or take exclusive audio focus — the chime is brief and should
mix over whatever's playing, matching the Android app's design.
"""

from __future__ import annotations

import os
from pathlib import Path

import gi

gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib  # noqa: E402

from . import schedule

_initialized = False


def _ensure_gst():
    global _initialized
    if not _initialized:
        Gst.init(None)
        _initialized = True


def sounds_dir() -> Path:
    """
    Directory holding the WAV clips.

    Resolution order: explicit env override, then the installed data dir, then
    the in-repo data/sounds/ for running uninstalled.
    """
    env = os.environ.get('BALBOACHIMES_SOUNDS_DIR')
    if env:
        return Path(env)
    installed = Path(GLib.get_user_data_dir()) / 'balboachimes' / 'sounds'
    if installed.is_dir():
        return installed
    return Path(__file__).resolve().parent.parent / 'data' / 'sounds'


def _clip_uri(name: str) -> str:
    return Gst.filename_to_uri(str(sounds_dir() / name))


class ChimePlayer:
    """
    Plays a list of clip filenames back-to-back through one playbin.

    Only one sequence runs at a time; starting a new one cancels the old.
    """

    def __init__(self):
        _ensure_gst()
        self._playbin = Gst.ElementFactory.make('playbin', 'chime-playbin')
        if self._playbin is None:
            raise RuntimeError("GStreamer 'playbin' element unavailable")
        self._queue: list[str] = []
        self._index = 0
        self._on_done = None
        self._playbin.connect('about-to-finish', self._on_about_to_finish)
        bus = self._playbin.get_bus()
        bus.add_signal_watch()
        bus.connect('message::eos', self._on_eos)
        bus.connect('message::error', self._on_error)

    def play_sequence(self, names: list[str], on_done=None):
        """
        Play ``names`` (clip filenames) in order. ``on_done`` fires once,
        after the last clip or on abort. Empty list calls on_done immediately.
        """
        self.stop()
        self._on_done = on_done
        if not names:
            self._finish()
            return
        self._queue = list(names)
        self._index = 0
        self._playbin.set_property('uri', _clip_uri(self._queue[0]))
        self._playbin.set_state(Gst.State.PLAYING)

    def stop(self):
        """
        Cancel any in-flight sequence (no on_done for the cancelled one).
        """
        self._playbin.set_state(Gst.State.NULL)
        self._queue = []
        self._index = 0
        self._on_done = None

    # --- internals -------------------------------------------------------
    def _on_about_to_finish(self, _playbin):
        # Called from a streaming thread; setting the uri property is safe and
        # is how gapless next-track is done with playbin.
        nxt = self._index + 1
        if nxt < len(self._queue):
            self._index = nxt
            self._playbin.set_property('uri', _clip_uri(self._queue[nxt]))

    def _on_eos(self, _bus, _msg):
        self._playbin.set_state(Gst.State.NULL)
        self._finish()

    def _on_error(self, _bus, msg):
        err, _debug = msg.parse_error()
        print(f'balboachimes: playback error: {err}')
        self._playbin.set_state(Gst.State.NULL)
        self._finish()

    def _finish(self):
        cb = self._on_done
        self._on_done = None
        self._queue = []
        self._index = 0
        if cb is not None:
            cb()


def play_sequence_blocking(names: list[str]) -> None:
    """
    Play a sequence and block on a private GLib main loop until it ends.

    Used by fire.py, which has no GTK main loop of its own.
    """
    loop = GLib.MainLoop()
    player = ChimePlayer()
    player.play_sequence(names, on_done=loop.quit)
    loop.run()


def noon_strike_sequence() -> list[str]:
    """
    top.wav + 12 dings — the test-button strike, ignoring all gates.
    """
    return [schedule.TOP] + [schedule.DING] * 12
