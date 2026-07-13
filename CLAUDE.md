# gtkbalboa — GNOME port of Balboa Chimes

Desktop (GNOME/GTK4/libadwaita, Python) port of the Android app in
`../balboa/`. The Android app plays carillon-style chimes at :00/:15/:30/:45
from the device's own audio output.

**Read `PORTING.md` for the full phased build plan.** It is the source of
truth for what to build and in what order. Start at Phase 0 unless code
already exists.

## Origin & decisions

This port was scoped in a conversation about the Android app (`../balboa/`,
see its `CLAUDE.md` for the original spec). Key decisions locked there:

- **Scheduling:** systemd **user timer** (`OnCalendar=*:00,15,30,45`,
  `Persistent=false`) firing a lightweight `fire.py`, NOT an always-running
  process. This is the AlarmManager/BootReceiver analog. A chime is a moment,
  not a task to catch up on: a quarter missed during suspend/off is never
  replayed — chimes play on the boundary or never, never late.
- **Notification dropped entirely** — no playing notification, no Stop action,
  no foreground-service survival logic.
- **Ringer mode dropped** — system volume/mute takes care of itself; no
  in-app checks.
- **"Only on home Wi-Fi" gate kept** — via NetworkManager (`NM.Client`, with
  `nmcli` fallback). Desktop has NO SSID-redaction problem (unlike Android
  14+), so all that Android permission machinery is gone.
- **Quick Settings tile → GNOME Shell extension (GJS).** Can't live in the
  GTK app; GNOME Shell owns the top-right system-menu pills. Design: a
  `QuickMenuToggle` on/off bound to `enabled`, plus a menu item for
  "Only at home" (bound to `only-at-home`). Separate deliverable, built last.
- **Config backend:** one **GSettings** schema is the shared source of truth
  for the app, the timer's `fire.py`, and the Shell extension.
- **Packaging:** plain **install.sh** for now (meson deferred). **No Flatpak**
  for now — it would force redesigning the scheduler and punching dconf
  sandbox-holes; the core modules stay Flatpak-agnostic so it's not a
  one-way door.

## Stack

Python 3 + PyGObject (`gi`), GTK4, libadwaita, GStreamer, GSettings,
NetworkManager, systemd user timer.

## Assets

WAVs come from the Android app: `../balboa/` (top.wav, ding.wav,
quarter_past.wav, half_past.wav, quarter_till.wav).
