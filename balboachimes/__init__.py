"""
Balboa Chimes — GNOME/GTK4 port of the Android carillon-chimes app.

Modules:
  settings  — Gio.Settings wrapper (shared config, mirrors Settings.kt)
  schedule  — next_quarter() / evaluate(), the pure scheduling logic
  homewifi  — current_ssid() / home_gating_usable() via NM (nmcli fallback)
  player    — GStreamer gapless sequence playback
  fire      — headless entry point run by the systemd user timer
  app       — the Adw.Application settings UI
"""

APP_ID = 'net.mahnamahna.BalboaChimes'
__version__ = '1.2'
