"""Vercel entry point: serves the THARA FastAPI app from the bundled, read-only database.

Copied to api/index.py by scripts/vercel_bundle.py; the bundle keeps the repository layout
(backend/thara, data/...), so paths resolve exactly as they do locally.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("THARA_READ_ONLY", "1")
os.environ.setdefault("THARA_DATA_DIR", str(ROOT / "data"))
os.environ.setdefault("THARA_DUCKDB_PATH", str(ROOT / "data" / "thara.duckdb"))
# the public site is served from its own origin; no cross-origin browser access is needed
os.environ.setdefault("THARA_CORS_ORIGINS", "")

from thara.api.main import app  # noqa: E402,F401
