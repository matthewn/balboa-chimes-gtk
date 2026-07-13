"""
Headless entry point run by the systemd user timer at every quarter hour.

    python -m balboachimes.fire

Reads the wall clock, evaluates the gates, and either plays the sequence or
exits silently. No GTK import — this must stay lightweight enough to run four
times an hour from a Type=oneshot service. This is the AlarmManager +
ChimeReceiver analog; scheduling itself is the timer's job.
"""

from __future__ import annotations

import sys
from datetime import datetime

# A chime is a moment: the :15 chimes play at :15 or never. The timer no
# longer replays missed quarters (Persistent=false), so every run should land
# within a second or two of its boundary. This guard only absorbs process/
# scheduler jitter — anything beyond it is not our boundary, so stay silent.
MAX_JITTER_MIN = 1


def main(argv=None) -> int:
    from . import schedule
    from .settings import Settings
    from . import homewifi

    now = datetime.now()

    # How far past the most recent quarter boundary are we? A systemd timer
    # only ever fires at or after its OnCalendar time, so lateness is the only
    # direction that matters. Beyond jitter, this isn't our boundary — the
    # moment has passed, so stay silent rather than chime late.
    lateness = now.minute % 15
    if lateness > MAX_JITTER_MIN:
        print(f'balboachimes.fire: {lateness}m past a quarter; not our moment, skipping')
        return 0

    settings = Settings()
    ssid = homewifi.current_ssid() if settings.only_at_home else None
    should_play, sequence, reason = schedule.evaluate(now, settings, ssid)

    if not should_play:
        print(f'balboachimes.fire: not playing — {reason}')
        return 0

    from . import player  # imports Gst; deferred so the skip path stays cheap
    print(f'balboachimes.fire: playing {sequence}')
    player.play_sequence_blocking(sequence)
    return 0


if __name__ == '__main__':
    sys.exit(main())
