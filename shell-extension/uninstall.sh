#!/usr/bin/env bash
# Disable and remove the Balboa Chimes GNOME Shell extension. Leaves the shared
# GSettings values in dconf alone (the app owns those).
set -euo pipefail

UUID='balboachimes@mahnamahna.net'
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions/$UUID"

if command -v gnome-extensions >/dev/null 2>&1; then
    gnome-extensions disable "$UUID" 2>/dev/null || true
fi
rm -rf "$DEST"
echo "Removed $UUID. Log out/in (Wayland) to clear it from the running Shell."
