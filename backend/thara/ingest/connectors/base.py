from __future__ import annotations

import logging
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from thara.registry.sources import DatasetSpec
from thara.storage import raw

log = logging.getLogger(__name__)


@dataclass
class CheckResult:
    dataset_id: str
    available: bool
    access: str
    detail: str
    remote_version: str | None = None


@dataclass
class FetchResult:
    dataset_id: str
    status: str  # success | unchanged | skipped | error
    snapshot: raw.Snapshot | None = None
    changed: bool = False
    message: str = ""
    n_files: int = 0
    bytes: int = 0
    files: list[dict] = field(default_factory=list)


def safe_filename(name: str) -> str:
    name = re.sub(r"[^\w.\-]+", "_", name).strip("_")
    return name[:150] or "file"


class Connector:
    """Base class. Subclasses implement ``check`` and ``_download(dest_dir) -> (files, meta)``."""

    def __init__(self, spec: DatasetSpec):
        self.spec = spec

    def check(self) -> CheckResult:  # pragma: no cover - abstract
        raise NotImplementedError

    def remote_version(self) -> str | None:
        """Cheap remote version token for change detection (None = unknown)."""
        return None

    def _download(self, dest: Path) -> tuple[list[dict], dict]:  # pragma: no cover - abstract
        raise NotImplementedError

    def fetch(self, force: bool = False) -> FetchResult:
        spec = self.spec
        prev = raw.latest_snapshot(spec.dataset_id)
        rv = None
        try:
            rv = self.remote_version()
        except Exception as e:  # version probe is best-effort
            log.warning("version probe failed for %s: %s", spec.dataset_id, e)
        if not force and prev and rv and prev.manifest.get("remote_version") == rv:
            return FetchResult(spec.dataset_id, "unchanged", prev, False,
                               f"remote version unchanged ({rv})")
        stamp, dest = raw.new_snapshot_dir(spec.dataset_id)
        manifest = {
            "dataset_id": spec.dataset_id, "source_id": spec.source_id, "connector": spec.connector,
            "original_url": spec.original_url, "license": spec.license,
            "retrieved_at": raw.utc_now_iso(), "remote_version": rv, "status": "in_progress",
        }
        try:
            files, meta = self._download(dest)
            manifest.update(meta)
            manifest["files"] = files
            if not files:
                raise RuntimeError("connector returned no files")
            # Content-level duplicate detection against the previous snapshot.
            if prev and not force:
                prev_hashes = {f["filename"]: f.get("sha256") for f in prev.manifest.get("files", [])}
                cur_hashes = {f["filename"]: f.get("sha256") for f in files}
                if prev_hashes == cur_hashes:
                    shutil.rmtree(dest)
                    return FetchResult(spec.dataset_id, "unchanged", prev, False,
                                       "content identical to previous snapshot (sha256)")
            manifest["status"] = "success"
            raw.write_manifest(dest, manifest)
            snap = raw.Snapshot(spec.dataset_id, stamp, dest, manifest)
            total = sum(f.get("bytes", 0) for f in files)
            return FetchResult(spec.dataset_id, "success", snap, True,
                               f"{len(files)} file(s), {total/1e6:.2f} MB", len(files), total, files)
        except Exception as e:
            manifest["status"] = "error"
            manifest["error"] = f"{type(e).__name__}: {e}"
            raw.write_manifest(dest, manifest)
            log.exception("fetch failed for %s", spec.dataset_id)
            return FetchResult(spec.dataset_id, "error", None, False, manifest["error"])
