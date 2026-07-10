"""
Pure scheduling logic — no GTK, no audio, no I/O.

Ports ChimeScheduler.nextQuarterHour / nextScheduledChime and
ChimeReceiver.sequenceFor, plus MainActivity.updateStatusLabel's gate walk,
into side-effect-free functions that take an explicit clock, Settings, and
current SSID. This is what makes the logic testable and what both fire.py and
the app's status line call.

Clip identifiers are bare WAV filenames; player.py resolves them to paths.
"""

from __future__ import annotations

from datetime import datetime, timedelta

# Clip filenames (match data/sounds/ and the Android res/raw names).
TOP = 'top.wav'
DING = 'ding.wav'
QUARTER_PAST = 'quarter_past.wav'
HALF_PAST = 'half_past.wav'
QUARTER_TILL = 'quarter_till.wav'

# Status strings, verbatim from the Android app's strings.xml. (Ringer
# silent/vibrate states are dropped on the desktop — see PORTING.md.)
STATUS_OFF = 'Chimes are off'
STATUS_NO_CLIPS = 'No chimes selected — nothing will play'
STATUS_QUIET = 'In quiet hours — chimes will not play'
STATUS_NOT_HOME = 'Not on home Wi-Fi — chimes will not play'
STATUS_WILL_PLAY = 'Chimes will play next at %s'


def next_quarter(now: datetime) -> datetime:
    """
    The next :00/:15/:30/:45 strictly after ``now``.

    If ``now`` is exactly on a quarter, advance to the following one.
    """
    base = now.replace(second=0, microsecond=0)
    current_quarter = (base.minute // 15) * 15
    candidate = base.replace(minute=current_quarter)
    nxt = candidate + timedelta(minutes=15)
    while nxt <= now:
        nxt += timedelta(minutes=15)
    return nxt


def _scheduled_minute(minute: int) -> int:
    """
    Round a (possibly slightly late) fire back to its quarter boundary.

    A timer that wakes a few minutes late lands just past its quarter; map it
    back. Mirrors ChimeReceiver.sequenceFor's `when` block. :53..:59 can't
    occur without an early fire, so there's no wrap case.
    """
    if minute < 8:
        return 0
    if minute < 23:
        return 15
    if minute < 38:
        return 30
    return 45


def sequence_for(when: datetime, settings) -> list[str]:
    """
    Clips to play for the quarter that ``when`` falls in, honoring the
    per-clip toggles. Empty list means nothing is armed for this minute.
    """
    minute = _scheduled_minute(when.minute)
    if minute == 0:
        seq: list[str] = []
        if settings.play_top:
            seq.append(TOP)
        if settings.play_hour_toll:
            # 24h -> 12h clock: 0 -> 12, 13 -> 1, ..., 23 -> 11.
            hour12 = ((when.hour + 11) % 12) + 1
            seq.extend([DING] * hour12)
        return seq
    if minute == 15:
        return [QUARTER_PAST] if settings.play_quarter else []
    if minute == 30:
        return [HALF_PAST] if settings.play_half else []
    if minute == 45:
        return [QUARTER_TILL] if settings.play_quarter else []
    return []


def _minute_is_armed(minute: int, settings) -> bool:
    if minute == 0:
        return settings.play_top or settings.play_hour_toll
    if minute == 15 or minute == 45:
        return settings.play_quarter
    if minute == 30:
        return settings.play_half
    return False


def next_scheduled_chime(now: datetime, settings) -> datetime | None:
    """
    Next quarter after ``now`` that would actually play: an armed minute
    outside quiet hours. None if none within two days (all clips off, or a
    quiet window covering the whole day). Ignores the home-Wi-Fi gate, which
    is a live network condition rather than a schedule property.
    """
    t = next_quarter(now)
    horizon = now + timedelta(days=2)
    while t < horizon:
        if _minute_is_armed(t.minute, settings) and not settings.is_in_quiet_hours(t):
            return t
        t += timedelta(minutes=15)
    return None


def should_play_home(settings, ssid: str | None) -> bool:
    """
    Home-Wi-Fi gate. True when gating is off, or on and connected to the
    configured SSID. False when the SSID can't be read or doesn't match.
    """
    if not settings.only_at_home:
        return True
    target = settings.home_ssid.strip()
    if not target:
        return False
    return ssid == target


def evaluate(now: datetime, settings, ssid: str | None):
    """
    Decide what happens at ``now`` given settings and the current SSID.

    Returns ``(should_play, sequence, reason)`` where ``reason`` is one of the
    STATUS_* strings. Walks the gates in the same order as the Android app so
    the reason surfaced is the first blocking one.
    """
    if not settings.enabled:
        return False, [], STATUS_OFF
    if settings.is_in_quiet_hours(now):
        return False, [], STATUS_QUIET
    if not should_play_home(settings, ssid):
        return False, [], STATUS_NOT_HOME
    sequence = sequence_for(now, settings)
    if not sequence:
        return False, [], STATUS_NO_CLIPS
    return True, sequence, ''


def status_line(now: datetime, settings, ssid: str | None,
                time_format: str = '%-I:%M %p') -> str:
    """
    The single status line for the app UI. Walks the same gates as
    evaluate but reports the *next* scheduled chime rather than the current
    minute, matching MainActivity.updateStatusLabel.
    """
    if not settings.enabled:
        return STATUS_OFF
    if settings.is_in_quiet_hours(now):
        return STATUS_QUIET
    if not should_play_home(settings, ssid):
        return STATUS_NOT_HOME
    nxt = next_scheduled_chime(now, settings)
    if nxt is None:
        return STATUS_NO_CLIPS
    return STATUS_WILL_PLAY % nxt.strftime(time_format)
