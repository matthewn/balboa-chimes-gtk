#!/usr/bin/env bash
# Install the Balboa Chimes GNOME Shell extension into the user's extensions
# tree, compile its bundled schema, and enable it. Separate from the app's
# install.sh because the Shell extension is an independent deliverable with its
# own lifecycle (see PORTING.md Phase 6). Reverse with ./uninstall.sh.
set -euo pipefail

UUID='balboachimes@mahnamahna.net'
SRC="$(cd "$(dirname "$0")" && pwd)/$UUID"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions/$UUID"

echo "Installing $UUID to $DEST"
rm -rf "$DEST"
mkdir -p "$DEST"
cp -r "$SRC/." "$DEST/"

# Compile the bundled schema so getSettings() can load it.
glib-compile-schemas "$DEST/schemas"

if command -v gnome-extensions >/dev/null 2>&1; then
    gnome-extensions enable "$UUID" || true
    echo
    echo "Enabled. On Wayland, log out and back in for the Shell to pick up"
    echo "the new extension; on X11 you can restart the Shell with Alt+F2, r."
else
    echo "Installed. Enable it with: gnome-extensions enable $UUID"
fi
