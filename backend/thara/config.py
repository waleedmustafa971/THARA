"""Central configuration for THARA.

All paths are resolved relative to the repository root unless overridden by
environment variables. Credentials for optional connectors are *only* read
from the environment and are never written to disk or logs.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")

PROCESSING_VERSION = "0.1.0"
COUNTRY_ISO3 = "SDN"
# Generic, non-identifying client name for outbound requests.
USER_AGENT = "THARA-research-pipeline/0.1 (humanitarian food-security research)"


@dataclass(frozen=True)
class Settings:
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("THARA_DATA_DIR", REPO_ROOT / "data")))
    duckdb_path: Path = field(
        default_factory=lambda: Path(os.getenv("THARA_DUCKDB_PATH", REPO_ROOT / "data" / "thara.duckdb"))
    )
    postgres_dsn: str | None = field(default_factory=lambda: os.getenv("THARA_POSTGRES_DSN"))
    http_timeout: float = float(os.getenv("THARA_HTTP_TIMEOUT", "180"))
    # Minimum seconds between requests to the same host (politeness).
    min_request_interval: float = float(os.getenv("THARA_MIN_REQUEST_INTERVAL", "1.0"))
    # Optional credentials (never required for the open pipeline).
    ipc_api_key: str | None = field(default_factory=lambda: os.getenv("IPC_API_KEY"))
    acled_email: str | None = field(default_factory=lambda: os.getenv("ACLED_EMAIL"))
    # ACLED retired access keys in 2025; the API now issues OAuth tokens for the myACLED email + password.
    acled_password: str | None = field(default_factory=lambda: os.getenv("ACLED_PASSWORD"))
    hapi_app_identifier: str | None = field(default_factory=lambda: os.getenv("HDX_HAPI_APP_IDENTIFIER"))
    earthdata_token: str | None = field(default_factory=lambda: os.getenv("EARTHDATA_TOKEN"))
    # Read-only deployments (e.g. serverless hosting with a read-only file system): the database is opened
    # read-only and API runs (scenarios, optimisation) are not written to the audit log.
    read_only: bool = field(default_factory=lambda: os.getenv("THARA_READ_ONLY", "").lower() in ("1", "true", "yes"))

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def analytical_dir(self) -> Path:
        return self.data_dir / "analytical"


settings = Settings()
