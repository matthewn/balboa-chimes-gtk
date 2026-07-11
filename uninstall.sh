#!/usr/bin/env bash
# Reverse install.sh. Leaves GSettings-stored preferences in dconf alone
# (run `dconf reset -f /net/mahnamahna/BalboaChimes/` to clear those too).
set -euo pipefail

APP_ID="net.mahnamahna.BalboaChimes"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
BIN_DIR="$HOME/.local/bin"

SCHEMA_DIR="$DATA_HOME/glib-2.0/schemas"
UNIT_DIR="$CONFIG_HOME/systemd/user"

echo "Stopping and disabling the timer..."
systemctl --user disable --now balboachimes.timer 2>/dev/null || true

rm -f "$UNIT_DIR/balboachimes.timer" "$UNIT_DIR/balboachimes.service"
systemctl --user daemon-reload 2>/dev/null || true

rm -rf "$DATA_HOME/balboachimes"
rm -f "$BIN_DIR/balboachimes" "$BIN_DIR/balboachimes-fire"
rm -f "$DATA_HOME/applications/$APP_ID.desktop"
ICON_BASE="$DATA_HOME/icons/hicolor"
find "$ICON_BASE" -type f \( -name "$APP_ID.png" -o -name "$APP_ID.svg" \) -delete 2>/dev/null || true
gtk-update-icon-cache -f -t "$ICON_BASE" 2>/dev/null || true

rm -f "$SCHEMA_DIR/$APP_ID.gschema.xml"
glib-compile-schemas "$SCHEMA_DIR" 2>/dev/null || true

# --- GNOME Shell extension --------------------------------------------------
# Always attempt removal (harmless if it was never installed) via the
# extension's own uninstaller, so its teardown stays the single source of truth.
SRC="$(cd "$(dirname "$0")" && pwd)"
if [ -x "$SRC/shell-extension/uninstall.sh" ]; then
    "$SRC/shell-extension/uninstall.sh" || true
fi

echo "Uninstalled. Preferences in dconf were left intact."
