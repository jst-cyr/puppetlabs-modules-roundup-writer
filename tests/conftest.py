"""Test setup: make scripts/ importable, as it is when a script runs from the repo root.

All tests run offline. Fixtures are small hand-made dicts shaped like the Forge v3
API, built by tests/helpers.py. None of them is a copy of a real Forge payload.
"""

import builtins
import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for path in (ROOT / "scripts", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Retries never wait in tests."""
    from lib import http_common
    monkeypatch.setattr(http_common.time, "sleep", lambda seconds: None)


@pytest.fixture
def cp1252_default(monkeypatch):
    """Text files opened without an explicit encoding use cp1252, as on a Windows console session."""
    real_open = io.open

    def windows_default_open(file, mode="r", buffering=-1, encoding=None, *args, **kwargs):
        if "b" not in mode and encoding in (None, "locale"):
            encoding = "cp1252"
        return real_open(file, mode, buffering, encoding, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", windows_default_open)
    monkeypatch.setattr(io, "open", windows_default_open)
