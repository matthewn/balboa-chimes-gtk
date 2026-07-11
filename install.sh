#!/usr/bin/env bash
# Install Balboa Chimes into the user's ~/.local tree: Python package, WAV
# clips, GSettings schema, .desktop entry, and the systemd user timer. No root,
# no new build tools. Reverse it with ./uninstall.sh.
set -euo pipefail

APP_ID="net.mahnamahna.BalboaChimes"
SRC="$(cd "$(dirname "$0")" && pwd)"

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
BIN_DIR="$HOME/.local/bin"

LIB_DIR="$DATA_HOME/balboachimes"           # package + sounds live here
SCHEMA_DIR="$DATA_HOME/glib-2.0/schemas"
DESKTOP_DIR="$DATA_HOME/applications"
ICON_BASE="$DATA_HOME/icons/hicolor"
UNIT_DIR="$CONFIG_HOME/systemd/user"

echo "Installing Balboa Chimes to $LIB_DIR"

# --- Python package + sounds ------------------------------------------------
mkdir -p "$LIB_DIR"
rm -rf "$LIB_DIR/balboachimes"
cp -r "$SRC/balboachimes" "$LIB_DIR/balboachimes"
rm -rf "$LIB_DIR/balboachimes/__pycache__"
mkdir -p "$LIB_DIR/sounds"
cp "$SRC"/data/sounds/*.wav "$LIB_DIR/sounds/"

# --- launcher scripts -------------------------------------------------------
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/balboachimes" <<EOF
#!/usr/bin/env bash
exec env PYTHONPATH="$LIB_DIR\${PYTHONPATH:+:\$PYTHONPATH}" python3 -m balboachimes "\$@"
EOF
cat > "$BIN_DIR/balboachimes-fire" <<EOF
#!/usr/bin/env bash
exec env PYTHONPATH="$LIB_DIR\${PYTHONPATH:+:\$PYTHONPATH}" python3 -m balboachimes.fire "\$@"
EOF
chmod +x "$BIN_DIR/balboachimes" "$BIN_DIR/balboachimes-fire"

# --- GSettings schema -------------------------------------------------------
mkdir -p "$SCHEMA_DIR"
cp "$SRC/data/$APP_ID.gschema.xml" "$SCHEMA_DIR/"
glib-compile-schemas "$SCHEMA_DIR"

# --- app icon ---------------------------------------------------------------
# Install PNGs at the standard hicolor sizes so the .desktop's Icon=$APP_ID
# resolves in the GNOME launcher.
cp -r "$SRC/data/icons/hicolor/." "$ICON_BASE/"
# gtk-update-icon-cache needs an index.theme in the target dir; borrow the
# system one if this per-user hicolor tree doesn't have its own yet.
if [ ! -f "$ICON_BASE/index.theme" ] && [ -f /usr/share/icons/hicolor/index.theme ]; then
    cp /usr/share/icons/hicolor/index.theme "$ICON_BASE/"
fi
gtk-update-icon-cache -f -t "$ICON_BASE" 2>/dev/null || true

# --- desktop entry ----------------------------------------------------------
mkdir -p "$DESKTOP_DIR"
cp "$SRC/data/$APP_ID.desktop" "$DESKTOP_DIR/"

# --- systemd user timer -----------------------------------------------------
mkdir -p "$UNIT_DIR"
cp "$SRC/data/systemd/balboachimes.service" "$UNIT_DIR/"
cp "$SRC/data/systemd/balboachimes.timer" "$UNIT_DIR/"
systemctl --user daemon-reload
systemctl --user enable --now balboachimes.timer

# --- GNOME Shell extension (Quick Settings tile) ----------------------------
# Only useful under GNOME Shell, and it's an independent deliverable with its
# own installer, so delegate rather than duplicate its logic here.
if command -v gnome-shell >/dev/null 2>&1 \
        && [[ "${XDG_CURRENT_DESKTOP:-}" == *GNOME* ]]; then
    echo
    echo "GNOME Shell detected — installing the Quick Settings extension..."
    "$SRC/shell-extension/install.sh"
else
    echo
    echo "GNOME Shell not detected — skipping the Quick Settings extension."
    echo "Install it later with: shell-extension/install.sh"
fi

echo
echo "Done. The chime timer is active:"
systemctl --user --no-pager status balboachimes.timer || true
echo
echo "If $BIN_DIR is not on your PATH, add it to run 'balboachimes' by name."
