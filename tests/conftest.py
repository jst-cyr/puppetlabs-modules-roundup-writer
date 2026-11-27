"""Test setup: make scripts/ importable, as it is when a script runs from the repo root.

All tests run offline. Fixtures are small hand-made dicts shaped like the Forge v3
API, built by tests/helpers.py. None of them is a copy of a real Forge payload.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for path in (ROOT / "scripts", ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
