"""
Shared test scaffolding — no third-party deps, stdlib unittest only.

Compiles the project's GSettings schema into a temp dir and points GSettings
at it with an in-memory backend, so tests can construct the real
``balboachimes.settings.Settings`` without touching the user's dconf. Importing
this module performs that setup exactly once, before any ``Gio.Settings`` is
created.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

_REPO = Path(__file__).resolve().parent.parent
_SCHEMA_SRC = _REPO / 'data' / 'net.mahnamahna.BalboaChimes.gschema.xml'

# All keys in the schema — used to reset state between tests (the memory
# backend is process-global, keyed by path, so instances share state).
_KEYS = (
    'enabled', 'top-of-hour', 'hour-toll', 'half-hour', 'quarter-hours',
    'quiet-enabled', 'quiet-start', 'quiet-end', 'only-at-home', 'home-ssid',
)


def _setup_schema() -> None:
    """
    Compile the schema to a temp dir and configure GSettings env vars.

    Must run before the first ``Gio.Settings.new`` in the process. Idempotent.
    """
    if os.environ.get('GSETTINGS_SCHEMA_DIR', '').startswith(tempfile.gettempdir()):
        return  # already set up in this process
    schema_dir = tempfile.mkdtemp(prefix='balboachimes-schema-')
    subprocess.run(
        ['cp', str(_SCHEMA_SRC), schema_dir], check=True,
    )
    result = subprocess.run(
        ['glib-compile-schemas', schema_dir],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f'glib-compile-schemas failed:\n{result.stderr}'
        )
    os.environ['GSETTINGS_SCHEMA_DIR'] = schema_dir
    os.environ['GSETTINGS_BACKEND'] = 'memory'


_setup_schema()

# Import only after the env is configured.
from balboachimes.settings import Settings  # noqa: E402


def fresh_settings() -> Settings:
    """
    A Settings whose every key is reset to its schema default.
    """
    s = Settings()
    for key in _KEYS:
        s.gsettings.reset(key)
    return s
