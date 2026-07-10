"""
Reads the current Wi-Fi SSID for the "only at home" gate.

Desktop has none of Android's SSID-redaction / background-location grief:
NetworkManager exposes the active connection's SSID to any local client. We
prefer the typed ``NM.Client`` binding and fall back to shelling out to
``nmcli`` when the gobject-introspection typelib isn't installed.
"""

from __future__ import annotations

import shutil
import subprocess

_nm_client = None  # cached NM.Client so we don't rebuild it per query


def _try_nm_ssid() -> str | None:
    """
    Active Wi-Fi SSID via the NM gi binding, or None if unavailable.
    """
    global _nm_client
    try:
        import gi

        gi.require_version('NM', '1.0')
        from gi.repository import NM
    except (ImportError, ValueError):
        return None

    try:
        if _nm_client is None:
            _nm_client = NM.Client.new(None)
        for ac in _nm_client.get_active_connections():
            devices = ac.get_devices()
            for dev in devices:
                # A Wi-Fi device's active access point carries the SSID.
                get_ap = getattr(dev, 'get_active_access_point', None)
                if get_ap is None:
                    continue
                ap = get_ap()
                if ap is None:
                    continue
                ssid = ap.get_ssid()
                if ssid is None:
                    continue
                # GBytes -> str.
                data = ssid.get_data()
                if data:
                    return data.decode('utf-8', 'replace')
        return None
    except Exception:
        return None


def _try_nmcli_ssid() -> str | None:
    """
    Active Wi-Fi SSID via `nmcli`, or None if it isn't installed / no Wi-Fi.
    """
    if shutil.which('nmcli') is None:
        return None
    try:
        out = subprocess.run(
            ['nmcli', '-t', '-f', 'active,ssid', 'dev', 'wifi'],
            capture_output=True, text=True, timeout=5, check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    for line in out.splitlines():
        # Format: "yes:MySSID" / "no:OtherSSID". SSIDs may contain escaped
        # colons (\:) but the leading active field never does.
        active, sep, ssid = line.partition(':')
        if sep and active == 'yes':
            ssid = ssid.replace('\\:', ':').strip()
            return ssid or None
    return None


def current_ssid() -> str | None:
    """
    SSID of the active Wi-Fi network, or None if not on Wi-Fi / unreadable.
    """
    ssid = _try_nm_ssid()
    if ssid is not None:
        return ssid
    return _try_nmcli_ssid()


def home_gating_usable() -> bool:
    """
    Whether the "only at home" gate can function: some SSID-reading path is
    available. Unlike Android there's no permission staircase — we just need
    NM or nmcli present. The app disables the SSID capture affordances when
    this is false.
    """
    if shutil.which('nmcli') is not None:
        return True
    try:
        import gi

        gi.require_version('NM', '1.0')
        from gi.repository import NM  # noqa: F401

        return True
    except (ImportError, ValueError):
        return False
