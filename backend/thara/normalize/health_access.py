"""Normalisers for the data added to answer THARA's health-access and humanitarian-access questions, and to give
a second population baseline.

* ``insecurity_insight_sdn``   – attacks on health care, aid workers, water and food systems: counts per state-month
* ``heigit_health_access_sdn`` – share of population within 30/60/120 min of a hospital / primary health care
* ``ocha_3w_sdn``              – organisations reporting activity per locality-month, overall and by cluster
* ``hapi_funding_sdn``         – national appeal requirements, funding and coverage (FTS)
* ``worldpop_sdn``             – WorldPop 1 km population summed over each locality, per year

Same contract as ``thara.normalize.datasets``: read only the latest raw snapshot, never modify raw files,
return (observations, indicator_definitions, extra_tables).
"""
from __future__ import annotations

import logging
import re

import numpy as np
import pandas as pd

from thara.normalize import common as C
from thara.normalize.datasets import _snap, ind

log = logging.getLogger(__name__)


def _month_start(s) -> pd.Series:
    return pd.to_datetime(s, errors="coerce").dt.to_period("M").dt.to_timestamp()


def _obs(df: pd.DataFrame, indicator: str, unit: str, nature=C.OBSERVED, quality=0.6, monthly=True) -> pd.DataFrame:
    """Observation frame from columns geo_id, geo_name, level, period, value (+ optional attributes)."""
    start = pd.to_datetime(df.period)
    end = start + pd.offsets.MonthEnd(0) if monthly else start + pd.offsets.YearEnd(0)
    return pd.DataFrame({
        "indicator": indicator, "value": df.value.astype(float).values, "unit": unit,
        "geographic_id": df.geo_id.values, "geographic_name": df.geo_name.values,
        "geographic_level": df.level.values, "geo_match_method": df.get("method", pd.Series("pcode", index=df.index)).values,
        "observation_date": start.values, "reporting_period_start": start.values, "reporting_period_end": end.values,
        "data_nature": nature, "quality_score": quality,
        "attributes": df["attributes"].values if "attributes" in df else None})


def _state_name(s) -> str | None:
    """Insecurity Insight state names ('Al Khartum State', 'North Kordufan') → COD spelling for the resolver."""
    if not isinstance(s, str) or s.strip().lower() in ("", "no information", "unknown"):
        return None
    s = re.sub(r"\s+stat\w*$", "", s.strip(), flags=re.I)
    s = s.replace("Kordufan", "Kordofan").replace("Khartum", "Khartoum")
    return re.sub(r"^Al\s+(?=Khartoum$)", "", s)


# ============================================================================ Insecurity Insight
# file pattern → (indicator, label, description, extra column summed into a second indicator)
II_FILES = {
    "attacks-on-health-care": ("ii_health_care_attacks", "Reported attacks on health care",
                               "Incidents of violence against health facilities, health workers, patients or "
                               "ambulances reported to Insecurity Insight.",
                               ("health_workers_killed", "Health workers killed", r"^Health Workers? Killed$")),
    "aid-worker-kika": ("ii_aid_worker_incidents", "Reported incidents affecting aid workers",
                        "Aid workers killed, injured, kidnapped or arrested.",
                        ("aid_workers_killed", "Aid workers killed", r"^Aid Workers Killed$")),
    "water-systems": ("ii_water_system_incidents", "Reported conflict incidents affecting water systems",
                      "Attacks damaging, contaminating or cutting off water sources and supply systems.", None),
    "food-systems": ("ii_food_system_incidents", "Reported conflict incidents affecting food systems",
                     "Attacks on markets, farms, food stores and people carrying out food activities.", None),
}


def normalize_insecurity_insight():
    did = "insecurity_insight_sdn"
    snap = _snap(did)
    resolver = C.GeoResolver()
    retrieved = pd.Timestamp(snap.manifest["retrieved_at"]).tz_localize(None).to_period("M").to_timestamp()
    frames, defs, coverage = [], [], {}
    for f in snap.files():
        key = next((k for k in II_FILES if k in f.name.lower()), None)
        if key is None:
            continue
        indicator, label, desc, extra = II_FILES[key]
        d = pd.read_excel(f)
        d = d[d.get("Country ISO", "SDN") == "SDN"].copy()
        d["period"] = _month_start(d.Date)
        d = d[d.period.notna() & (d.period < retrieved)]  # the current month is still being compiled
        d["adm1_id"] = [resolver.adm1(_state_name(s)).geo_id for s in d["Admin 1"]]
        unplaced = d.adm1_id.isna()
        if unplaced.any():
            C.record_quality(did, f"{indicator}_state_unknown", "info",
                             f"{label}: incidents with no or unmatched state ('No Information' etc.) count only in "
                             "the national total.", int(unplaced.sum()))
        cols = {indicator: None}
        if extra:
            ecol = next((c for c in d.columns if re.match(extra[2], str(c), re.I)), None)
            if ecol:
                d[extra[0]] = pd.to_numeric(d[ecol], errors="coerce").fillna(0)
                cols[f"ii_{extra[0]}"] = extra[0]
        d["_one"] = 1
        for out_ind, src in cols.items():
            col = src or "_one"
            st = d[d.adm1_id.notna()].groupby(["adm1_id", "period"])[col].sum().reset_index()
            st = st.assign(geo_id=st.adm1_id, geo_name=[resolver.name(g) for g in st.adm1_id], level="adm1",
                           value=st[col])
            nat = d.groupby("period")[col].sum().reset_index().assign(geo_id="SD", geo_name="Sudan", level="adm0")
            nat["value"] = nat[col]
            frames.append(_obs(pd.concat([st, nat], ignore_index=True), out_ind, "count", quality=0.55))
        coverage[indicator] = (str(d.period.min())[:7], str(d.period.max())[:7])
        defs.append(ind(indicator, label, "count", "health" if key != "aid-worker-kika" else "access",
                        desc + " Counts per state and month; the provider censors coordinates. Reported incidents "
                        "only: counts follow reporting as well as events.", True))
        if extra and f"ii_{extra[0]}" in cols:
            defs.append(ind(f"ii_{extra[0]}", extra[1], "persons", defs[-1]["domain"],
                            f"{extra[1]} in reported incidents, per state and month.", True))
    out = C.build_observations(pd.concat(frames, ignore_index=True), did, snap)
    C.record_quality(did, "coverage_windows", "info",
                     "; ".join(f"{k}: {a} to {b}" for k, (a, b) in coverage.items()) +
                     ". Within these windows a state-month without a report is counted as 0 reported incidents "
                     "in features; outside them it is missing.", 0)
    return out, defs, {"ii_coverage": pd.DataFrame([{"indicator": k, "first_month": a, "last_month": b}
                                                    for k, (a, b) in coverage.items()])}


# ============================================================================ HeiGIT health access
HEIGIT_RANGES = {1800: "30min", 3600: "60min", 7200: "120min"}


def normalize_heigit():
    did = "heigit_health_access_sdn"
    snap = _snap(did)
    resolver = C.GeoResolver()
    frames, defs, unmatched = [], [], set()
    for f in snap.files():
        cat = "hospital" if "hospital" in f.name.lower() else "phc"
        d = pd.read_csv(f)
        d = d[(d.range_type == "TIME") & d.range.isin(HEIGIT_RANGES)].copy()
        ms = []
        for lvl, name in zip(d.admin_level, d.name):
            if lvl == "ADM0":
                ms.append(C.GeoMatch("SD", 0, "pcode", None, 1))
            elif lvl == "ADM1":
                ms.append(resolver.adm1(name))
            else:
                ms.append(resolver.resolve(None, name))
        d["geo_id"] = [m.geo_id for m in ms]
        d["method"] = [m.method for m in ms]
        d["level"] = d.admin_level.str.lower()
        unmatched |= set(d.loc[d.geo_id.isna(), "name"].astype(str))
        d = d[d.geo_id.notna()]
        # Bands are cumulative and a unit has a row for a band only if someone lives within it: every listed
        # unit has the 120-min row, so a missing shorter band means 0 people within it. A unit's total
        # population is band population / band share, taken from its widest band with a non-zero share.
        sh = d[d.population_share > 0].sort_values("range")
        totals = (sh.population / (sh.population_share / 100.0)).groupby(sh.id).last()
        units = d.drop_duplicates("id")[["id", "geo_id", "level", "method"]].assign(total=lambda x: x.id.map(totals))
        for rng, tag in HEIGIT_RANGES.items():
            band = d[d.range == rng].set_index("id").population
            u = units.assign(pop_in=units.id.map(band).fillna(0))
            # several provider units can resolve to one locality: pool them population-weighted
            agg = (u.groupby(["geo_id", "level", "method"], dropna=False)
                   .agg(pop_in=("pop_in", "sum"), pop_tot=("total", "sum")).reset_index())
            agg["value"] = np.where(agg.pop_tot > 0, agg.pop_in / agg.pop_tot, 0.0)
            agg["value"] = agg.value.clip(0, 1)
            agg["geo_name"] = [resolver.name(g_) or ("Sudan" if g_ == "SD" else g_) for g_ in agg.geo_id]
            agg["period"] = "2026-02-01"
            indicator = f"{cat}_access_{tag}_share"
            frames.append(_obs(agg, indicator, "share", nature=C.DERIVED, quality=0.5, monthly=False))
            what = "a hospital" if cat == "hospital" else "primary health care"
            defs.append(ind(indicator, f"Population within {tag.replace('min', ' min')} drive of {what}",
                            "share", "health",
                            f"Share of the population within {tag.replace('min', ' minutes')} by car of {what} mapped "
                            "in OpenStreetMap (HeiGIT, Feb 2026). Potential access before damage and closures: not "
                            "current functionality.", False, C.DERIVED))
    if unmatched:
        C.record_quality(did, "unmatched_units", "warning",
                         "HeiGIT units whose names matched no COD locality: " + ", ".join(sorted(unmatched)[:12]),
                         len(unmatched))
    return C.build_observations(pd.concat(frames, ignore_index=True), did, snap), defs, {}


# ============================================================================ OCHA 3W
CLUSTER_GROUPS = {"health": r"^health", "wash": r"water|wash", "nutrition": r"nutrition",
                  "food_security": r"food security|livelihood"}


def read_3w(path) -> pd.DataFrame:
    d = pd.read_excel(path, sheet_name=0)
    cols = {c: re.sub(r"\s+", "_", str(c).strip().lower()) for c in d.columns}
    d = d.rename(columns=cols)
    d = d.rename(columns={"cluster_name": "cluster"})
    need = {"reporting_month", "state", "locality", "cluster"}
    if not need <= set(d.columns):
        raise ValueError(f"{path.name}: expected columns {sorted(need)}, got {list(d.columns)}")
    d["org"] = d.get("org_acronym").fillna(d.get("org_name")) if "org_acronym" in d else d.org_name
    d["org"] = d.org.astype(str).str.strip().str.upper()
    d["period"] = _month_start(d.reporting_month.astype(str).str[:7])
    return d[d.period.notna()][["period", "state", "locality", "cluster", "org"]]


def normalize_ocha_3w():
    did = "ocha_3w_sdn"
    snap = _snap(did)
    resolver = C.GeoResolver()
    d = pd.concat([read_3w(f) for f in snap.files()], ignore_index=True).drop_duplicates()
    keys = d[["state", "locality"]].drop_duplicates()
    # Same-named localities carry a state suffix, but not always as COD spells them: the 3W writes
    # "Ar Rahad-GD" where COD has "Ar Rahad", and "As Salam - SD" as COD does. Try as given, then unsuffixed.
    def _resolve(state, loc):
        m = resolver.resolve(state, loc)
        if m.level != 2:
            m = resolver.resolve(state, re.sub(r"\s*-\s*[A-Z]{2}$", "", str(loc)))
        return m
    keys["m"] = [_resolve(s, l) for s, l in zip(keys.state, keys.locality)]
    keys["geo_id"] = [m.geo_id if m.level == 2 else None for m in keys.m]
    keys["method"] = [m.method for m in keys.m]
    d = d.merge(keys.drop(columns="m"), on=["state", "locality"], how="left")
    bad = d.geo_id.isna()
    if bad.any():
        C.record_quality(did, "locality_unmatched", "warning",
                         "3W rows whose locality matched no COD locality (excluded): " +
                         ", ".join(sorted({f"{a}/{b}" for a, b in d.loc[bad, ['state', 'locality']].values})[:10]),
                         int(bad.sum()))
    d = d[~bad]
    months = sorted(d.period.unique())
    units = list(resolver.units.index[resolver.units.level == 2])
    grid = pd.MultiIndex.from_product([units, months], names=["geo_id", "period"]).to_frame(index=False)
    frames, defs = [], []
    groups = {"all": None, **CLUSTER_GROUPS}
    for g, rx in groups.items():
        sub = d if rx is None else d[d.cluster.astype(str).str.contains(rx, case=False, regex=True)]
        n = sub.groupby(["geo_id", "period"]).org.nunique().rename("value").reset_index()
        # every locality is covered by every monthly 3W release: no reporting organisation = 0
        full = grid.merge(n, on=["geo_id", "period"], how="left").fillna({"value": 0})
        full["geo_name"] = [resolver.name(x) for x in full.geo_id]
        full["level"] = "adm2"
        full["method"] = "name_match"
        indicator = f"partners_{g}"
        frames.append(_obs(full, indicator, "organisations", quality=0.6))
        what = "any cluster" if g == "all" else g.replace("_", " ") + " cluster"
        defs.append(ind(indicator, f"Organisations reporting activity ({what})", "organisations", "access",
                        f"Distinct organisations that reported activities in the locality that month ({what}), OCHA "
                        "3W. Falls when organisations withdraw or lose access, and also when reports are late.",
                        False))
    C.record_quality(did, "months_covered", "info",
                     f"Monthly 3W from {str(months[0])[:7]} to {str(months[-1])[:7]}; localities without a "
                     "reporting organisation in a covered month are stored as 0.", len(months))
    return C.build_observations(pd.concat(frames, ignore_index=True), did, snap), defs, {}


# ============================================================================ FTS funding
def normalize_hapi_funding():
    did = "hapi_funding_sdn"
    snap = _snap(did)
    d = pd.read_csv(snap.files()[0])
    d = d[d.location_code == "SDN"].copy()
    for c in ("requirements_usd", "funding_usd"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["year"] = pd.to_datetime(d.reference_period_start).dt.year
    retrieved_year = pd.Timestamp(snap.manifest["retrieved_at"]).year
    d = d[d.year <= retrieved_year]  # pledges booked against future years are not funding for a past appeal
    appeals = d[d.requirements_usd.notna() & (d.requirements_usd > 0)]
    y = appeals.groupby("year").agg(requirements=("requirements_usd", "sum"), funding=("funding_usd", "sum"))
    y["coverage"] = y.funding / y.requirements
    rows = []
    for col, unit in (("requirements", "USD"), ("funding", "USD"), ("coverage", "share")):
        r = y[[col]].rename(columns={col: "value"}).reset_index()
        r = r.assign(geo_id="SD", geo_name="Sudan", level="adm0", period=pd.to_datetime(r.year.astype(str) + "-01-01"))
        rows.append(_obs(r, f"humanitarian_{col}" if col != "coverage" else "humanitarian_funding_coverage",
                         unit, quality=0.8, monthly=False))
    defs = [ind("humanitarian_requirements", "Humanitarian appeal requirements (FTS)", "USD", "access",
                "Sum of requirements of appeals for Sudan that year.", None),
            ind("humanitarian_funding", "Humanitarian funding received against appeals (FTS)", "USD", "access",
                "Funding reported against those appeals; keeps rising after the year ends.", False),
            ind("humanitarian_funding_coverage", "Share of appeal requirements funded (FTS)", "share", "access",
                "Funding / requirements. The current year is incomplete.", False)]
    return C.build_observations(pd.concat(rows, ignore_index=True), did, snap), defs, {}


# ============================================================================ WorldPop
def zonal_sums(tif, adm2) -> pd.Series:
    """Population per locality: rasterise locality ids on the 1 km grid and sum the cells (cell centre rule)."""
    import rasterio
    from rasterio import features
    with rasterio.open(tif) as src:
        arr = src.read(1, masked=True).filled(0).astype("float64")
        arr[arr < 0] = 0
        shapes = ((geom, i + 1) for i, geom in enumerate(adm2.to_crs(src.crs).geometry))
        lab = features.rasterize(shapes, out_shape=arr.shape, transform=src.transform, fill=0, dtype="int32")
    sums = np.bincount(lab.ravel(), weights=arr.ravel(), minlength=len(adm2) + 1)
    return pd.Series(sums[1:], index=adm2.adm2_pcode.values)


def normalize_worldpop():
    import geopandas as gpd
    from thara.config import settings
    did = "worldpop_sdn"
    snap = _snap(did)
    resolver = C.GeoResolver()
    adm2 = gpd.read_file(settings.processed_dir / "geo" / "sdn_adm2.geojson")[["adm2_pcode", "geometry"]]
    rows = []
    for f in sorted(snap.files()):
        m = re.search(r"sdn_pop_(\d{4})_cn_1km", f.name, re.I)
        if not m:
            continue
        yr = int(m.group(1))
        s = zonal_sums(f, adm2)
        df = s.rename("value").reset_index().rename(columns={"index": "geo_id"})
        df["adm1_id"] = [resolver.units.loc[g, "adm1_id"] for g in df.geo_id]
        st = df.groupby("adm1_id").value.sum().reset_index().rename(columns={"adm1_id": "geo_id"})
        nat = pd.DataFrame({"geo_id": ["SD"], "value": [df.value.sum()]})
        for lvl, t in (("adm2", df), ("adm1", st), ("adm0", nat)):
            rows.append(t[["geo_id", "value"]].assign(level=lvl, period=f"{yr}-01-01"))
    d = pd.concat(rows, ignore_index=True)
    d["geo_name"] = [resolver.name(g) or "Sudan" for g in d.geo_id]
    d["method"] = "zonal_sum"
    obs = _obs(d, "population_worldpop", "persons", nature=C.ESTIMATE, quality=0.6, monthly=False)
    out = C.build_observations(obs, did, snap)
    return out, [ind("population_worldpop", "Population (WorldPop constrained, 1 km grid)", "persons", "population",
                     "WorldPop modelled estimate for 1 January of the year, summed over the locality. Does not "
                     "reflect displacement since April 2023.", None, C.ESTIMATE)], {}


NORMALIZERS = {
    "insecurity_insight_sdn": normalize_insecurity_insight,
    "heigit_health_access_sdn": normalize_heigit,
    "ocha_3w_sdn": normalize_ocha_3w,
    "hapi_funding_sdn": normalize_hapi_funding,
    "worldpop_sdn": normalize_worldpop,
}
