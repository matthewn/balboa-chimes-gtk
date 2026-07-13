# Balboa Chimes → GNOME: Build Plan

Port of the Android "Balboa Chimes" app (../balboa/) to GNOME desktop.

**Locked decisions:** plain install script (no meson yet) · menu-style Quick
Settings tile (on/off toggle + "Only at home" menu item) · app + timer first,
Shell extension as fast-follow · no Flatpak · no notification · no ringer-mode
logic · systemd user timer for scheduling.

**Stack:** Python 3 + PyGObject (`gi`), GTK4, libadwaita, GStreamer, GSettings,
NetworkManager (via `gi`'s `NM` or `nmcli`), systemd user timer.

---

## Phase 0 — Project skeleton & config backend

1. Repo layout: `balboachimes/` Python package, `data/` for schema + systemd
   units + sounds, `shell-extension/` stubbed for later.
2. **GSchema** — `net.mahnamahna.BalboaChimes.gschema.xml`, keys: `enabled`,
   `only-at-home`, `home-ssid`, `top-of-hour`, `hour-toll`, `half-hour`,
   `quarter-hours`, `quiet-start`, `quiet-end`. Defaults match Android app
   (quiet 22:00–07:00, all clips on).
3. **`settings.py`** — thin wrapper over `Gio.Settings`, passes through
   `changed::` signal. Mirrors `Settings.kt`.
4. Copy WAVs into `data/sounds/`.

Milestone: schema compiles/installs to `~/.local/share/glib-2.0/schemas/`;
REPL can read/write keys.

## Phase 1 — Core logic (no UI, no audio)

1. **`schedule.py`**
   - `next_quarter(now)` → next :00/:15/:30/:45.
   - `evaluate(now, settings, ssid)` → `(should_play, sequence, reason)`.
     Master switch, quiet-hours (midnight wrap), home-Wi-Fi gate, "no clips
     selected." Returns the exact status strings from the Android app.
2. **`homewifi.py`** — `current_ssid()` via `NM.Client` (preferred) with
   `nmcli -t -f active,ssid dev wifi` fallback; `home_gating_usable()`.

Milestone: `evaluate()` correct for hand-built clock/settings/SSID inputs.

## Phase 2 — Audio

1. **`player.py`** — GStreamer. `play_sequence(list_of_wav_paths)` gapless
   (single `playbin` advancing via `about-to-finish`, or explicit chaining).
   Hour = `top.wav` + N×`ding.wav` (12-hour clock, noon/midnight = 12);
   quarters = single clip.
2. `play_noon_strike()` for the test button (top + 12 dings, ignores all gates).

Milestone: quarter clip and full hour strike both play gaplessly to active
output.

## Phase 3 — Scheduler (systemd timer + fire entry point)

Replaces AlarmManager / ChimeReceiver / BootReceiver.

1. **`fire.py`** — `python -m balboachimes.fire`: read wall clock →
   `schedule.evaluate()` → play or exit silently. No GTK import.
2. **`balboachimes.timer`** — `OnCalendar=*:00,15,30,45`, `Persistent=false`
   (a chime is a moment, not a task to catch up on: a quarter missed during
   suspend/off is gone, never replayed on resume). `fire.py` keeps a tiny
   ±1-min jitter guard so only a real boundary fire chimes.
3. **`balboachimes.service`** — `Type=oneshot` running `fire.py`.

Milestone: `systemctl --user enable --now balboachimes.timer`; chimes fire on
the quarter with the app closed; respects all gates.

## Phase 4 — App UI

1. **`app.py`** — `Adw.Application` + `Adw.ApplicationWindow` with
   `Adw.PreferencesPage`:
   - Master `Adw.SwitchRow`
   - `Adw.ExpanderRow` of per-clip switches
   - Quiet-hours start/end pickers
   - "Only at home" switch + SSID row with "use current network" capture
     button (disabled when `home_gating_usable()` is false)
   - Live **status line** (`Adw.Banner`/label) driven by GSettings `changed`
     + periodic tick + NM state-change signal → `schedule.evaluate()`
   - **Test button** → `player.play_noon_strike()`
2. Widgets bind to GSettings (`settings.bind`) → state shared with timer and
   extension for free.
3. `.desktop` file for the app grid.

Milestone: full settings UI; live status line; test button; changes affect
next `fire.py` immediately.

## Phase 5 — Install script

1. **`install.sh`** — copy package + WAVs + `.desktop` into `~/.local/`,
   install & `glib-compile-schemas` the GSchema, install systemd units,
   `systemctl --user enable --now balboachimes.timer`. ~30 lines, no new tools.
2. **`uninstall.sh`** — reverse it.

Milestone: clean machine → `install.sh` → working app + active timer.

## Phase 6 — GNOME Shell extension (fast-follow, separate deliverable)

Can't live in the Python app — Quick Settings pills are owned by GNOME Shell.

1. **`shell-extension/`** — GJS `QuickSettings.QuickMenuToggle`: toggle bound
   to `enabled`, menu item bound to `only-at-home`. Reads host dconf, shared
   with the app.
2. **`metadata.json`** — pin supported GNOME Shell version(s).
3. Install to `~/.local/share/gnome-shell/extensions/…`, enable via
   `gnome-extensions enable`.

Milestone: pill in top-right system menu toggles chimes; menu item flips
home-only; app UI reflects changes instantly (shared GSettings).

---

## Explicitly dropped from the Android app

Notification + Stop action · `ChimeService` (foreground-service survival) ·
ringer-mode checks · all runtime-permission staircases · SSID-redaction
workarounds · audio output-routing code. Platform-defense the desktop makes
unnecessary.

## Risks / watch-items

- **Suspend/resume:** `Persistent=false` means a quarter slept through is
  simply skipped — the desired behavior (chimes play on the boundary or never,
  never late). `fire.py`'s ±1-min jitter guard is belt-and-suspenders.
- **NM SSID access:** confirm `NM.Client` works without extra privilege; keep
  the `nmcli` fallback.
- **Extension ↔ Shell version churn:** extensions break across GNOME releases;
  why it's decoupled and last.

## Deferred (not now)

- **meson** build system — using a plain install script for now; can switch to
  meson later if the app wants "proper GNOME citizen" packaging.
- **Flatpak** — would force redesigning the scheduler (timer → sandboxed
  background-portal service) and adding dconf sandbox-holes to restore shared
  config. The app/player/wifi/settings modules are Flatpak-agnostic, so
  deferring doesn't paint us into a corner.
