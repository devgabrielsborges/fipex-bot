"""
conftest.py — project-level pytest configuration.

Adds ``src/`` to sys.path so tests can import ``fipex_bot`` without installing
the package first.  Also loads ``.env`` if python-dotenv is available, so local
runs pick up env vars automatically.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure src/ is importable
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Optionally load .env for local development
try:
    from dotenv import load_dotenv  # type: ignore[import-untyped]

    load_dotenv()
except ImportError:
    pass
