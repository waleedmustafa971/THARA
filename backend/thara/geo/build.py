"""Build the geographic database from COD-AB + COD-PS.

Produces:
  * ``geo_units``      – ADM0/1/2 units with simplified GeoJSON geometry, centroids,
                         equal-area km², COD-PS population.
  * ``geo_aliases``    – normalised names (EN, AR, COD ref names, HAPI provider names).
  * ``geo_adjacency``  – rook adjacency between localities and between states with
                         shared border length (used by spatial models).
  * ``data/processed/geo/*.geojson`` – full-resolution boundaries (provenance).
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import geopandas as gpd
import pandas as pd

from thara.config import settings
from thara.geo.names import normalize
from thara.storage import db, raw

log = logging.getLogger(__name__)
EQUAL_AREA = "ESRI:102022"  # Africa Albers Equal Area Conic
SIMPLIFY_TOL_DEG = 0.004    # ~400 m, for web delivery only


def _load_level(zip_path, level: int) -> gpd.GeoDataFrame:
    return gpd.read_file(f"zip://{zip_path}!sdn_admin{level}.geojson")


def build_geography() -> dict:
    snap_ab = raw.latest_snapshot("cod_ab_sdn")
    snap_ps = raw.latest_snapshot("cod_ps_sdn")
    if snap_ab is None:
        raise RuntimeError("COD-AB not ingested; run ingestion first")
    zp = snap_ab.file("geojson.zip")
    version = f"COD-AB {snap_ab.manifest.get('dataset_date', '')} snapshot {snap_ab.stamp}"

    pop = {}
    pop_year = None
    if snap_ps:
        for lvl in (0, 1, 2):
            for yr in (2025, 2024):
                try:
                    p = snap_ps.file(f"adm{lvl}_{yr}")
                except FileNotFoundError:
                    continue
                dfp = pd.read_csv(p)
                code = f"ADM{lvl}_PCODE"
                pop.update(dict(zip(dfp[code], dfp["T_TL"].astype(float))))
                pop_year = pop_year or yr
                break

    out_dir = settings.processed_dir / "geo"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, aliases = [], []
    gdfs = {}
    for lvl in (0, 1, 2):
        g = _load_level(zp, lvl).to_crs(4326)
        g.to_file(out_dir / f"sdn_adm{lvl}.geojson", driver="GeoJSON")
        area = g.to_crs(EQUAL_AREA).area / 1e6
        cent = g.to_crs(EQUAL_AREA).representative_point().to_crs(4326)
        simp = g.geometry.simplify(SIMPLIFY_TOL_DEG, preserve_topology=True)
        gdfs[lvl] = g
        for i, r in g.iterrows():
            pc = r[f"adm{lvl}_pcode"]
            name_en = r[f"adm{lvl}_name"]
            rec = {
                "geo_id": pc, "level": lvl, "name_en": name_en, "name_ar": r.get(f"adm{lvl}_name1"),
                "parent_id": None if lvl == 0 else (r["adm0_pcode"] if lvl == 1 else r["adm1_pcode"]),
                "adm1_id": r.get("adm1_pcode") if lvl >= 1 else None,
                "adm1_name": r.get("adm1_name") if lvl >= 1 else None,
                "centroid_lon": float(cent.iloc[i].x), "centroid_lat": float(cent.iloc[i].y),
                "area_km2": float(area.iloc[i]),
                "population": pop.get(pc), "population_year": pop_year if pc in pop else None,
                "population_source": "COD-PS (CBS Sudan / UNFPA)" if pc in pop else None,
                "valid_on": str(r.get("valid_on"))[:10], "boundary_version": version,
                "geometry_geojson": json.dumps(simp.iloc[i].__geo_interface__, separators=(",", ":")),
            }
            rows.append(rec)
            for col, src in ((f"adm{lvl}_name", "cod_en"), (f"adm{lvl}_ref_name", "cod_ref"),
                             (f"adm{lvl}_name2", "cod_alt"), (f"adm{lvl}_name3", "cod_alt")):
                v = r.get(col)
                if v:
                    aliases.append({"alias_norm": normalize(v), "alias": v, "geo_id": pc, "level": lvl,
                                    "source": src})
    units = pd.DataFrame(rows)
    manual = pd.read_csv(Path(__file__).parent / "data" / "manual_aliases.csv")
    for r in manual.itertuples():
        aliases.append({"alias_norm": normalize(r.alias), "alias": r.alias, "geo_id": r.geo_id,
                        "level": int(r.level), "source": "manual_curated"})

    # Adjacency (rook: shared boundary length > 0.5 km)
    adj = []
    for lvl in (1, 2):
        g = gdfs[lvl].to_crs(EQUAL_AREA)
        code = f"adm{lvl}_pcode"
        sidx = g.sindex
        for i, geom in enumerate(g.geometry):
            for j in sidx.query(geom, predicate="intersects"):
                if j <= i:
                    continue
                shared = geom.boundary.intersection(g.geometry.iloc[j].boundary).length / 1000
                if shared > 0.5:
                    a, b = g.iloc[i][code], g.iloc[j][code]
                    adj += [{"geo_id": a, "neighbor_id": b, "level": lvl, "shared_border_km": shared},
                            {"geo_id": b, "neighbor_id": a, "level": lvl, "shared_border_km": shared}]
    adj = pd.DataFrame(adj)
    aliases = pd.DataFrame(aliases).drop_duplicates(["alias_norm", "geo_id"])

    db.init_schema()
    with db.session() as con:
        db.replace_table_rows(con, "geo_units", units)
        db.replace_table_rows(con, "geo_aliases", aliases)
        db.replace_table_rows(con, "geo_adjacency", adj)
    log.info("geo: %d units, %d aliases, %d adjacency pairs", len(units), len(aliases), len(adj) // 2)
    return {"units": len(units), "aliases": len(aliases), "adjacency_pairs": len(adj) // 2}


def add_aliases_from_crosswalk(df: pd.DataFrame, source: str) -> int:
    """Register provider names → p-code pairs learned from an authoritative crosswalk (e.g. HAPI)."""
    if df.empty:
        return 0
    df = df.dropna(subset=["alias", "geo_id"]).copy()
    df["alias_norm"] = df["alias"].map(normalize)
    df["source"] = source
    with db.session() as con:
        existing = con.execute("SELECT alias_norm, geo_id FROM geo_aliases").df()
        df = df.merge(existing, on=["alias_norm", "geo_id"], how="left", indicator=True)
        df = df[df["_merge"] == "left_only"].drop(columns="_merge").drop_duplicates(["alias_norm", "geo_id"])
        if len(df):
            con.register("_al", df[["alias_norm", "alias", "geo_id", "level", "source"]])
            con.execute("INSERT INTO geo_aliases SELECT * FROM _al")
    return len(df)
