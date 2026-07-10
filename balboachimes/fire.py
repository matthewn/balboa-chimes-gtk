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

# Guard against Persistent=true replaying a long-missed quarter after the
# machine was suspended/off: if we're woken well past our boundary, the moment
# has passed — skip rather than chime at a wrong-sounding time. A late wake of
# a few minutes still maps back to its quarter (see schedule._scheduled_minute).
MAX_LATENESS_MIN = 5


def main(argv=None) -> int:
    from . import schedule
    from .settings import Settings
    from . import homewifi

    now = datetime.now()

    # How far past the most recent quarter boundary are we?
    lateness = now.minute % 15
    if lateness > MAX_LATENESS_MIN and (15 - lateness) > MAX_LATENESS_MIN:
        # Neither just-after a quarter nor about to hit one: a stale replay.
        print(f'balboachimes.fire: {lateness}m off a quarter; skipping stale fire')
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
