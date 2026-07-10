/*
 * Balboa Chimes — GNOME Shell Quick Settings tile.
 *
 * A QuickMenuToggle whose on/off state is bound to the GSettings key
 * `enabled`, plus a menu switch bound to `only-at-home`. Both keys live in the
 * shared `net.mahnamahna.BalboaChimes` schema (bundled here under schemas/,
 * same dconf path as the app and the timer's fire.py), so toggling here is
 * reflected instantly in the app UI and honored by the next scheduled chime.
 *
 * There is no scheduling or playback logic in the extension — it is purely a
 * view over the shared config, matching the locked design in PORTING.md.
 */

import GObject from 'gi://GObject';
import Gio from 'gi://Gio';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {
    QuickMenuToggle,
    SystemIndicator,
} from 'resource:///org/gnome/shell/ui/quickSettings.js';

const ICON_NAME = 'alarm-symbolic';

const ChimesToggle = GObject.registerClass(
class ChimesToggle extends QuickMenuToggle {
    _init(settings) {
        super._init({
            title: 'Balboa Chimes',
            iconName: ICON_NAME,
            toggleMode: true,
        });

        this._settings = settings;

        // Master on/off — 'checked' is a real GObject property, so a plain
        // two-way binding keeps it in step with the app and the timer.
        this._settings.bind(
            'enabled', this, 'checked', Gio.SettingsBindFlags.DEFAULT);

        // Menu header mirrors the tile.
        this.menu.setHeader(ICON_NAME, 'Balboa Chimes');

        // 'Only at home' gate. PopupSwitchMenuItem.state isn't reliably
        // bindable via Gio.Settings.bind, so sync it by hand both ways.
        this._homeItem = new PopupMenu.PopupSwitchMenuItem(
            'Only when on home Wi-Fi',
            this._settings.get_boolean('only-at-home'));
        this._homeItem.connect('toggled', (_item, state) => {
            this._settings.set_boolean('only-at-home', state);
        });
        this._homeChangedId = this._settings.connect(
            'changed::only-at-home', () => {
                this._homeItem.setToggleState(
                    this._settings.get_boolean('only-at-home'));
                this._syncSubtitle();
            });
        this.menu.addMenuItem(this._homeItem);

        this._syncSubtitle();
        this._enabledChangedId = this._settings.connect(
            'changed::enabled', () => this._syncSubtitle());
    }

    // Subtitle reflects the effective mode at a glance: Off / On / home-only.
    _syncSubtitle() {
        if (!this._settings.get_boolean('enabled'))
            this.subtitle = null;
        else if (this._settings.get_boolean('only-at-home'))
            this.subtitle = 'Home Wi-Fi only';
        else
            this.subtitle = 'On';
    }

    destroy() {
        if (this._homeChangedId) {
            this._settings.disconnect(this._homeChangedId);
            this._homeChangedId = 0;
        }
        if (this._enabledChangedId) {
            this._settings.disconnect(this._enabledChangedId);
            this._enabledChangedId = 0;
        }
        super.destroy();
    }
});

const ChimesIndicator = GObject.registerClass(
class ChimesIndicator extends SystemIndicator {
    _init(settings) {
        super._init();
        this._toggle = new ChimesToggle(settings);
        this.quickSettingsItems.push(this._toggle);
    }
});

export default class BalboaChimesExtension extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._indicator = new ChimesIndicator(this._settings);
        Main.panel.statusArea.quickSettings.addExternalIndicator(
            this._indicator);
    }

    disable() {
        // Tear everything down: extensions must fully clean up on lock-screen
        // disable, and leaking the toggle would double it on re-enable.
        this._indicator?.quickSettingsItems.forEach(item => item.destroy());
        this._indicator?.destroy();
        this._indicator = null;
        this._settings = null;
    }
}
