# GNOME Shell extension — Quick Settings tile

A Quick Settings toggle for Balboa Chimes. It can't live in the GTK app —
GNOME Shell owns the top-right system-menu pills — so it's a separate GJS
deliverable (PORTING.md Phase 6).

## What it does

- A `QuickMenuToggle` ("Balboa Chimes") whose on/off state binds to the
  GSettings key `enabled`.
- A menu switch, "Only when on home Wi-Fi", bound to `only-at-home`.
- The subtitle reflects the effective mode (Off / On / Home Wi-Fi only).

It carries **no** scheduling or playback logic — it's purely a view over the
shared `net.mahnamahna.BalboaChimes` schema. The schema is bundled under
`schemas/` and points at the same dconf path the app and timer use, so all
three stay in sync automatically: flip the tile and the app UI updates live and
the next scheduled `fire.py` honors it.

## Layout

```
balboachimes@mahnamahna.net/
  metadata.json        uuid, supported shell-versions (45–50), settings-schema
  extension.js         ESM extension (SystemIndicator + QuickMenuToggle)
  schemas/             bundled copy of the shared GSettings schema
```

## Install

```sh
./install.sh      # copies the bundle, compiles the schema, enables it
./uninstall.sh    # disable + remove
```

On Wayland (the default), log out and back in for the Shell to load a newly
installed extension; on X11 you can restart the Shell with `Alt+F2`, `r`.

The extension is independent of the app install — but it's only useful
alongside the app + timer, since those are what actually chime. The bundled
schema shares dconf with them regardless of install order.

## Notes / watch-items

- **Shell version churn.** Extensions break across GNOME releases; that's why
  this is decoupled and shipped last. Built against the GNOME 45+ ESM /
  QuickSettings API; bump `shell-version` in `metadata.json` as new releases
  are verified.
- `enabled`/`only-at-home` are booleans; the tri-state ChimeMode from the
  Android app is derived from the two, same as the app.
