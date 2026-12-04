"""Raw layer: immutable, timestamped snapshots of source files with manifests.

Layout::

    data/raw/<dataset_id>/<YYYYMMDDTHHMMSSZ>/<file>
    data/raw/<dataset_id>/<YYYYMMDDTHHMMSSZ>/manifest.json

Files in the raw layer are never modified after being written.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from thara.config import settings


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Snapshot:
    dataset_id: str
    stamp: str
    path: Path
    manifest: dict

    def file(self, name_contains: str) -> Path:
        for f in self.manifest.get("files", []):
            if name_contains.lower() in f["filename"].lower():
                return self.path / f["filename"]
        raise FileNotFoundError(f"{name_contains!r} not in snapshot {self.path}")

    def files(self) -> list[Path]:
        return [self.path / f["filename"] for f in self.manifest.get("files", [])]


def dataset_dir(dataset_id: str) -> Path:
    return settings.raw_dir / dataset_id


def new_snapshot_dir(dataset_id: str) -> tuple[str, Path]:
    stamp = utc_stamp()
    p = dataset_dir(dataset_id) / stamp
    p.mkdir(parents=True, exist_ok=False)
    return stamp, p


def write_manifest(path: Path, manifest: dict) -> None:
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")


def list_snapshots(dataset_id: str) -> list[Snapshot]:
    d = dataset_dir(dataset_id)
    if not d.exists():
        return []
    out = []
    for sub in sorted(d.iterdir()):
        m = sub / "manifest.json"
        if sub.is_dir() and m.exists():
            man = json.loads(m.read_text(encoding="utf-8"))
            if man.get("status") == "success":
                out.append(Snapshot(dataset_id, sub.name, sub, man))
    return out


def latest_snapshot(dataset_id: str) -> Snapshot | None:
    snaps = list_snapshots(dataset_id)
    return snaps[-1] if snaps else None
