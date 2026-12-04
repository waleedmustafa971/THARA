"""Shared normalisation utilities: geographic resolution, observation construction,
quality scoring and persistence to the processed + analytical layers."""
from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from thara.config import PROCESSING_VERSION, settings
from thara.geo.names import best_match, normalize
from thara.registry.sources import DATASET_INDEX
from thara.storage import db, raw

log = logging.getLogger(__name__)

OBS_COLUMNS = [
    "observation_id", "source_id", "dataset_id", "indicator", "geographic_id", "geographic_name",
    "geographic_level", "geo_match_method", "observation_date", "reporting_period_start",
    "reporting_period_end", "value", "unit", "original_value", "original_unit", "source_url",
    "publication_date", "retrieval_date", "quality_score", "confidence_level", "missingness_status",
    "processing_version", "data_nature", "attributes",
]

# data_nature vocabulary (Principle: distinguish kinds of information)
OBSERVED = "observed"                      # measured / reported observation
OFFICIAL_ASSESSMENT = "official_assessment"  # e.g. IPC current classification
OFFICIAL_PROJECTION = "official_projection"  # e.g. IPC projection (not an observation)
IPC_COMPATIBLE = "ipc_compatible_assessment"
IPC_COMPATIBLE_PROJECTION = "ipc_compatible_projection"
SATELLITE_ESTIMATE = "satellite_estimate"
ESTIMATE = "estimate"                      # key-informant/statistical estimate
PLANNING_FIGURE = "planning_figure"        # HNO people-in-need
DERIVED = "derived"                        # computed by THARA from source data


@dataclass
class GeoMatch:
    geo_id: str | None
    level: int | None
    method: str
    adm1_id: str | None = None
    score: float = 0.0


class GeoResolver:
    """Resolve provider place names / codes to COD p-codes.

    Order: (1) valid p-code, (2) exact normalised alias within parent state,
    (3) fuzzy match within parent state (score ≥ 0.86), (4) exact alias anywhere
    (only if unique), else unmatched. Never silently assigns a unit: the method
    is always recorded.
    """

    def __init__(self):
        with db.session(read_only=False) as con:
            units = con.execute("SELECT geo_id, level, name_en, parent_id, adm1_id FROM geo_units").df()
            aliases = con.execute("SELECT alias_norm, geo_id, level FROM geo_aliases").df()
        self.units = units.set_index("geo_id")
        self.valid = set(units.geo_id)
        self.adm1_by_norm: dict[str, str] = {}
        self.adm2_by_state: dict[str, dict[str, str]] = {}
        self.adm2_global: dict[str, set[str]] = {}
        for _, a in aliases.iterrows():
            if a.level == 1:
                self.adm1_by_norm[a.alias_norm] = a.geo_id
            elif a.level == 2:
                parent = self.units.loc[a.geo_id, "parent_id"]
                self.adm2_by_state.setdefault(parent, {})[a.alias_norm] = a.geo_id
                self.adm2_global.setdefault(a.alias_norm, set()).add(a.geo_id)
        self._cache: dict = {}

    def name(self, geo_id: str | None) -> str | None:
        return None if geo_id is None or geo_id not in self.valid else self.units.loc[geo_id, "name_en"]

    def adm1(self, name: str | None) -> GeoMatch:
        if not name or (isinstance(name, float) and np.isnan(name)):
            return GeoMatch(None, None, "missing")
        n = normalize(name)
        if n in self.adm1_by_norm:
            g = self.adm1_by_norm[n]
            return GeoMatch(g, 1, "alias_exact", g, 1.0)
        g, s = best_match(name, self.adm1_by_norm, cutoff=0.8)
        if g:
            return GeoMatch(g, 1, "fuzzy", g, s)
        return GeoMatch(None, None, "unmatched")

    def resolve(self, adm1_name=None, adm2_name=None, pcode=None) -> GeoMatch:
        key = (adm1_name, adm2_name, pcode)
        if key in self._cache:
            return self._cache[key]
        m = self._resolve(adm1_name, adm2_name, pcode)
        self._cache[key] = m
        return m

    def _resolve(self, adm1_name, adm2_name, pcode) -> GeoMatch:
        if isinstance(pcode, str) and pcode in self.valid:
            lvl = int(self.units.loc[pcode, "level"])
            return GeoMatch(pcode, lvl, "pcode", self.units.loc[pcode, "adm1_id"], 1.0)
        a1 = self.adm1(adm1_name)
        if not adm2_name or (isinstance(adm2_name, float) and np.isnan(adm2_name)):
            return a1
        n = normalize(adm2_name)
        if a1.geo_id:
            cands = self.adm2_by_state.get(a1.geo_id, {})
            if n in cands:
                return GeoMatch(cands[n], 2, "alias_exact", a1.geo_id, 1.0)
            g, s = best_match(adm2_name, cands)
            if g:
                return GeoMatch(g, 2, "fuzzy", a1.geo_id, s)
        glob = self.adm2_global.get(n, set())
        if len(glob) == 1:
            g = next(iter(glob))
            return GeoMatch(g, 2, "alias_exact_cross_state", self.units.loc[g, "adm1_id"], 0.9)
        return GeoMatch(None, None, "unmatched", a1.geo_id, 0.0)


def _oid(*parts) -> str:
    return hashlib.sha1("|".join("" if p is None else str(p) for p in parts).encode()).hexdigest()[:20]


def build_observations(df: pd.DataFrame, dataset_id: str, snapshot: raw.Snapshot,
                       source_url: str | None = None) -> pd.DataFrame:
    """Complete a partially-specified observation frame with provenance columns.

    ``df`` must contain at least: indicator, value, unit, observation_date and
    geographic fields; optional columns are filled with documented defaults.
    """
    spec = DATASET_INDEX[dataset_id]
    out = df.copy()
    out["source_id"] = spec.source_id
    out["dataset_id"] = dataset_id
    out["source_url"] = source_url or spec.original_url
    out["retrieval_date"] = snapshot.manifest.get("retrieved_at")
    pub = snapshot.manifest.get("publication_date")
    if "publication_date" not in out:
        out["publication_date"] = pd.to_datetime(str(pub)[:10], errors="coerce") if pub else pd.NaT
    out["processing_version"] = PROCESSING_VERSION
    defaults = {"confidence_level": "not_reported", "missingness_status": "observed",
                "original_unit": out.get("unit"), "geo_match_method": "pcode", "attributes": None,
                "reporting_period_start": out.get("observation_date"),
                "reporting_period_end": out.get("observation_date")}
    for k, v in defaults.items():
        if k not in out:
            out[k] = v
        elif v is not None:  # partially-specified column: fill only the unspecified rows
            out[k] = out[k].where(out[k].notna(), v)
    if "original_value" not in out:
        out["original_value"] = out["value"].astype("string")
    out.loc[out["value"].isna() & (out["missingness_status"] == "observed"), "missingness_status"] = \
        "missing_in_source"
    for c in ("observation_date", "reporting_period_start", "reporting_period_end", "publication_date"):
        out[c] = pd.to_datetime(out[c], errors="coerce").dt.date
    out["original_value"] = out["original_value"].astype("string")
    if "attributes" in out:
        out["attributes"] = out["attributes"].map(
            lambda a: json.dumps(a, default=str, sort_keys=True) if isinstance(a, dict) else a)
    out["observation_id"] = [
        _oid(dataset_id, r.indicator, r.geographic_id, r.geographic_name, r.reporting_period_start,
             r.reporting_period_end, r.attributes)
        for r in out[["indicator", "geographic_id", "geographic_name", "reporting_period_start",
                      "reporting_period_end", "attributes"]].itertuples()
    ]
    dup = out.duplicated("observation_id", keep="first")
    if dup.any():
        log.warning("%s: dropping %d duplicate observations", dataset_id, int(dup.sum()))
        out = out[~dup]
    return out[OBS_COLUMNS]


def persist(dataset_id: str, obs: pd.DataFrame, extra_tables: dict[str, pd.DataFrame] | None = None) -> dict:
    """Write processed parquet and replace the dataset's rows in the observations table."""
    pdir = settings.processed_dir / dataset_id
    pdir.mkdir(parents=True, exist_ok=True)
    obs.to_parquet(pdir / "observations.parquet", index=False)
    for name, t in (extra_tables or {}).items():
        t.to_parquet(pdir / f"{name}.parquet", index=False)
    with db.session() as con:
        db.replace_table_rows(con, "observations", obs, "dataset_id = ?", [dataset_id])
        dates = pd.to_datetime(obs["observation_date"], errors="coerce")
        cov = obs["geographic_level"].value_counts().to_dict()
        con.execute(
            "UPDATE datasets SET n_observations=?, observation_start=?, observation_end=?, "
            "geographic_coverage=? WHERE dataset_id=?",
            [len(obs), dates.min().date() if dates.notna().any() else None,
             dates.max().date() if dates.notna().any() else None,
             json.dumps({k: int(v) for k, v in cov.items()}), dataset_id])
    return {"dataset_id": dataset_id, "n_observations": len(obs)}


def quality_from_match(method: str) -> float:
    return {"pcode": 0.0, "alias_exact": 0.0, "hapi_crosswalk": 0.0, "alias_exact_cross_state": -0.05,
            "fuzzy": -0.1, "unmatched": -0.2, "missing": 0.0}.get(method, -0.1)


def record_quality(dataset_id: str, check_name: str, status: str, detail: str, n_affected: int = 0) -> None:
    """Append a data-quality finding (used by normalisers for exclusions/reconciliation)."""
    from thara.storage.raw import utc_now_iso
    with db.session() as con:
        con.execute("DELETE FROM data_quality_reports WHERE dataset_id=? AND check_name=?", [dataset_id, check_name])
        con.execute("INSERT INTO data_quality_reports VALUES (?,?,?,?,?,?,?)",
                    [_oid(dataset_id, check_name), dataset_id, check_name, status, detail, int(n_affected),
                     utc_now_iso()])
