"""Export a static DEMO SNAPSHOT of the API for the frontend.

    python -m thara.demo [--out ../frontend/public/demo]

The snapshot is a frozen copy of real API responses generated from the current
database (real data, not synthetic). It lets the web app run without a backend
(`VITE_DEMO=1 npm run build`). It is labelled everywhere as a static snapshot with
its generation time; scenario simulation and optimisation (POST) are unavailable.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import quote

from fastapi.testclient import TestClient

from thara.api.main import app
from thara.config import REPO_ROOT
from thara.storage import db, raw


def key(path: str) -> str:
    """Must match frontend/src/lib/api.ts demoKey()."""
    return re.sub(r"[^A-Za-z0-9]+", "_", path.removeprefix("/api/v1/")).strip("_")


def paths() -> list[str]:
    c = TestClient(app)
    ps = ["/api/v1/health", "/api/v1/overview", "/api/v1/geography/geojson?level=1", "/api/v1/geography/geojson?level=2",
          "/api/v1/map/layers", "/api/v1/food-security/analyses", "/api/v1/food-security/forecasts",
          "/api/v1/famine-risk/estimates", "/api/v1/agriculture/stress", "/api/v1/displacement", "/api/v1/models",
          "/api/v1/models/comparison/food-security", "/api/v1/models/comparison/prices", "/api/v1/features",
          "/api/v1/data-sources", "/api/v1/data-quality", "/api/v1/audit-log?limit=200", "/api/v1/scenarios",
          # Arabic place names (gazetteer) for the Arabic interface
          "/api/v1/geography/localities", "/api/v1/geography/states"]
    ps += [f"/api/v1/map/layer/{lyr['id']}" for lyr in c.get("/api/v1/map/layers").json()]
    ps += [f"/api/v1/markets/prices?commodity={quote(x)}" for x in ("Sorghum", "Millet", "Wheat flour")]
    ps += [f"/api/v1/models/{m['model_id']}/evaluation" for m in c.get("/api/v1/models").json()]
    for a in {(r["analysis"], r["validity"]) for r in c.get("/api/v1/food-security/analyses").json()}:
        for lvl in ("adm2", "ipc_area", "adm1"):
            ps.append(f"/api/v1/food-security/observations?level={lvl}&analysis={quote(a[0])}"
                      f"&validity={quote(a[1])}&limit=10000")
    with db.session(read_only=True) as con:
        geo = [r[0] for r in con.execute("SELECT geo_id FROM geo_units WHERE level=2").fetchall()]
        dss = [r[0] for r in con.execute("SELECT dataset_id FROM datasets WHERE last_snapshot IS NOT NULL").fetchall()]
    ps += [f"/api/v1/regions/{g}" for g in geo]
    ps += [f"/api/v1/data-sources/{d}/provenance" for d in dss]
    return ps


def export(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    c = TestClient(app)
    n, size = 0, 0
    for p in paths():
        r = c.get(p)
        if r.status_code != 200:
            continue
        f = out / f"{key(p)}.json"
        f.write_bytes(r.content)
        n += 1
        size += len(r.content)
    meta = {"kind": "THARA demo snapshot", "generated_at": raw.utc_now_iso(), "n_files": n, "bytes": size,
            "note": "Frozen copy of real API responses. Not live; POST features unavailable."}
    (out / f"{key('/api/v1/_meta')}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":  # pragma: no cover
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO_ROOT / "frontend" / "public" / "demo"))
    print(export(Path(ap.parse_args().out)))
