"""Normalisers for the data added to close the crop-mask, subnational-production and nutrition gaps.

* ``asap_cropland_sdn``          – JRC ASAP crop/rangeland-masked indicators, GAUL2 units → COD localities
* ``fewsnet_crop_production_sdn`` – state crop production (Ministry of Agriculture / FAO CFSAM via FEWS NET)
* ``unicef_gam_caseload_sdn``     – Nutrition Cluster under-5 acute-malnutrition caseloads by locality
* ``s3m_ii_sdn_2018``             – S3M II 2018 survey: wasting, stunting, MUAC by locality (pre-war baseline)

Same contract as ``thara.normalize.datasets``: read only the latest raw snapshot, never modify raw files,
return (observations, indicator_definitions, extra_tables).
"""
from __future__ import annotations

import logging
import re

import numpy as np
import pandas as pd

from thara.normalize import common as C
from thara.normalize.datasets import _snap, ind, slug
from thara.storage import raw

log = logging.getLogger(__name__)
EQUAL_AREA = "ESRI:102022"

# ============================================================================ JRC ASAP
# monthly aggregation of each dekadal variable: (indicator, label, unit, how, description)
ASAP_VARS = {
    "fpar_z_crop": ("asap_fpar_z_crop", "Cropland FPAR anomaly (z-score)", "z-score", "mean",
                    "Fraction of absorbed photosynthetically active radiation over the ASAP crop mask, standardised "
                    "against the unit's own history for the same dekad; monthly mean of dekads. Negative = less green "
                    "vegetation on cropland than usual."),
    "fparc_z_crop_season": ("asap_fparc_z_crop_season", "Cropland season-cumulative FPAR anomaly (z-score)",
                            "z-score", "last",
                            "z-score of FPAR accumulated from the start of the growing season to the date, over cropland "
                            "that is inside its growing cycle; value at the last dekad of the month. Defined only during "
                            "the growing season."),
    "fpar_z_rangeland": ("asap_fpar_z_rangeland", "Rangeland FPAR anomaly (z-score)", "z-score", "mean",
                         "As the cropland FPAR anomaly, over the ASAP rangeland mask (pastoral areas)."),
    "spi3_crop": ("asap_spi3_crop", "SPI-3 over cropland", "SPI", "last",
                  "Standardised Precipitation Index, 3-month scale, averaged over cropland; value at the last dekad of "
                  "the month. Below −1 = moderately dry."),
    "rain_crop": ("asap_rain_crop_mm", "Rainfall over cropland, monthly total", "mm", "sum",
                  "Sum of the three dekadal rainfall totals averaged over cropland; only complete months are kept."),
    "wsi_z_crop_season": ("asap_wsi_z_crop_season", "Crop water satisfaction anomaly (z-score)", "z-score", "last",
                          "z-score of the crop Water Satisfaction Index from ASAP's water-balance model, for cropland "
                          "inside its growing cycle; value at the last dekad of the month."),
}
ASAP_MIN_COVERAGE = 0.5   # share of a locality's estimated cropland that must lie in units with data


def asap_crosswalk(asap: "gpd.GeoDataFrame", adm2: "gpd.GeoDataFrame") -> pd.DataFrame:  # noqa: F821
    """Area-overlap crosswalk between ASAP GAUL2 units and COD localities.

    For each (locality, ASAP unit) pair returns the overlap area and the estimated cropland and rangeland in the
    overlap, assuming the unit's cropland is spread uniformly within it (the unit's km2_crop / km2_tot).
    ASAP units for Sudan follow the COD localities closely, so most localities have a single partner.
    """
    import geopandas as gpd
    a = asap.to_crs(EQUAL_AREA)[["asap2_id", "name2", "km2_tot", "km2_crop", "km2_range", "geometry"]].copy()
    b = adm2.to_crs(EQUAL_AREA)[["adm2_pcode", "geometry"]].copy()
    b["adm2_km2"] = b.area / 1e6
    ov = gpd.overlay(b, a, how="intersection", keep_geom_type=True)
    ov["overlap_km2"] = ov.area / 1e6
    tot = ov.km2_tot.replace(0, np.nan)
    ov["crop_km2"] = ov.overlap_km2 * (ov.km2_crop / tot).fillna(0)
    ov["range_km2"] = ov.overlap_km2 * (ov.km2_range / tot).fillna(0)
    ov["frac_of_adm2"] = ov.overlap_km2 / ov.adm2_km2
    return pd.DataFrame(ov.drop(columns="geometry"))[
        ["adm2_pcode", "asap2_id", "name2", "adm2_km2", "overlap_km2", "frac_of_adm2", "crop_km2", "range_km2"]]


def asap_monthly(dek: pd.DataFrame, how: str) -> pd.DataFrame:
    """Dekadal series (region_id, date, value) → monthly per region: mean, sum (complete months only) or the
    value at the month's last dekad."""
    d = dek.dropna(subset=["value"]).copy()
    d["month"] = d.date.dt.to_period("M").dt.to_timestamp()
    g = d.sort_values("date").groupby(["region_id", "month"])
    out = g.agg(n_dekads=("value", "size"), last_day=("date", "max"))
    if how == "mean":
        out["value"] = g.value.mean()
    elif how == "sum":
        out["value"] = g.value.sum()
        out.loc[out.n_dekads < 3, "value"] = np.nan
    else:
        out["value"] = g.value.last()
        out.loc[out.last_day.dt.day < 21, "value"] = np.nan  # last dekad of the month not yet available
    return out.reset_index()


def to_localities(monthly: pd.DataFrame, cw: pd.DataFrame, weight: str) -> pd.DataFrame:
    """Weighted mean of unit values per locality (weights = estimated cropland/rangeland in the overlap).
    Returns value, coverage (share of the locality's weight carried by units with data) and the main unit."""
    w = cw[["adm2_pcode", "asap2_id", weight]].rename(columns={weight: "w"})
    w = w[w.w > 0]
    totw = w.groupby("adm2_pcode").w.sum().rename("w_total")
    j = monthly.merge(w, left_on="region_id", right_on="asap2_id")
    j = j[j.value.notna()]
    j["wv"] = j.w * j.value
    agg = j.groupby(["adm2_pcode", "month"]).agg(wv=("wv", "sum"), w=("w", "sum"), n_dekads=("n_dekads", "min"),
                                                 n_units=("asap2_id", "nunique")).reset_index()
    agg = agg.merge(totw, on="adm2_pcode")
    agg["value"] = agg.wv / agg.w
    agg["coverage"] = agg.w / agg.w_total
    main = w.sort_values("w").groupby("adm2_pcode").tail(1).set_index("adm2_pcode").asap2_id
    agg["main_asap2_id"] = agg.adm2_pcode.map(main)
    return agg[agg.coverage >= ASAP_MIN_COVERAGE].drop(columns=["wv", "w", "w_total"])


def normalize_asap():
    import geopandas as gpd
    from thara.config import settings
    snap = _snap("asap_cropland_sdn")
    resolver = C.GeoResolver()
    bnd = gpd.read_file(f"zip://{snap.file('gaul2_asap')}")
    bnd = bnd[pd.to_numeric(bnd.asap0_id, errors="coerce") == 165]
    adm2 = gpd.read_file(settings.processed_dir / "geo" / "sdn_adm2.geojson")
    cw = asap_crosswalk(bnd, adm2)
    fit = cw.sort_values("frac_of_adm2").groupby("adm2_pcode").frac_of_adm2.last()
    C.record_quality("asap_cropland_sdn", "asap_unit_crosswalk", "info",
                     f"{int((fit >= 0.8).sum())} of {len(fit)} localities lie ≥80% inside one ASAP GAUL2 unit; "
                     "values for the rest are cropland-weighted means of the overlapping units.", int((fit < 0.8).sum()))

    frames, dek_tables = [], []
    for f in snap.manifest["files"]:
        v = f.get("asap_variable")
        if not v:
            continue
        indicator, _, unit, how, _ = ASAP_VARS[v["slug"]]
        d = pd.read_csv(snap.path / f["filename"])
        d = d[d.country_id == 165]
        d["date"] = pd.to_datetime(d.date.astype(str), format="%Y%m%d")
        d["value"] = pd.to_numeric(d.value, errors="coerce")
        dek_tables.append(d[["region_id", "region_name", "date", "value"]].assign(variable=v["slug"]))
        m = asap_monthly(d, how)
        loc = to_localities(m, cw, "range_km2" if "rangeland" in v["slug"] else "crop_km2")
        q = 0.8 - 0.2 * (1 - loc.coverage)
        frames.append(pd.DataFrame({
            "indicator": indicator, "value": loc.value, "unit": unit, "geographic_id": loc.adm2_pcode,
            "geographic_name": loc.adm2_pcode.map(resolver.name), "geographic_level": "adm2",
            "geo_match_method": "asap_area_overlap", "observation_date": loc.month,
            "reporting_period_start": loc.month, "reporting_period_end": loc.month + pd.offsets.MonthEnd(0),
            "data_nature": C.SATELLITE_ESTIMATE, "quality_score": q.round(3),
            "missingness_status": np.where(loc.n_dekads >= 3, "observed", "partial_period"),
            "attributes": [{"asap_variable": v["slug"], "monthly": how, "n_dekads": int(n), "n_asap_units": int(u),
                            "main_asap2_id": int(a), "mask_coverage": round(float(c), 3)}
                           for n, u, a, c in zip(loc.n_dekads, loc.n_units, loc.main_asap2_id, loc.coverage)]}))
    # static cropland / rangeland share of each locality (from the ASAP v04 masks, via unit statistics)
    sh = cw.groupby("adm2_pcode").agg(crop=("crop_km2", "sum"), rng=("range_km2", "sum"), km2=("adm2_km2", "first"))
    for col, indicator in (("crop", "cropland_share"), ("rng", "rangeland_share")):
        frames.append(pd.DataFrame({
            "indicator": indicator, "value": (sh[col] / sh.km2).clip(0, 1).values, "unit": "share (0-1)",
            "geographic_id": sh.index, "geographic_name": [resolver.name(g) for g in sh.index],
            "geographic_level": "adm2", "geo_match_method": "asap_area_overlap",
            "observation_date": pd.Timestamp("2023-12-01"), "reporting_period_start": pd.Timestamp("2023-12-01"),
            "reporting_period_end": pd.Timestamp("2023-12-01"), "data_nature": C.DERIVED, "quality_score": 0.75,
            "attributes": [{"mask": "ASAP v04 (2023), unit area fractions spread uniformly"}] * len(sh)}))
    obs = pd.concat(frames, ignore_index=True)
    out = C.build_observations(obs, "asap_cropland_sdn", snap)
    defs = [ind(i, lab, u, "agriculture", desc + " Source: JRC ASAP.", False if "z" in u or u == "SPI" else None,
                C.SATELLITE_ESTIMATE) for i, lab, u, _, desc in ASAP_VARS.values()]
    defs += [ind("cropland_share", "Cropland share of locality area (ASAP mask)", "share (0-1)", "agriculture",
                 "Estimated share of the locality covered by cropland in the ASAP v04 crop mask (2023). Static.",
                 None, C.DERIVED),
             ind("rangeland_share", "Rangeland share of locality area (ASAP mask)", "share (0-1)", "agriculture",
                 "Estimated share covered by rangeland in the ASAP v04 rangeland mask (2023). Static.", None,
                 C.DERIVED)]
    return out, defs, {"asap_dekadal": pd.concat(dek_tables, ignore_index=True), "asap_crosswalk": cw}


# ============================================================ FEWS NET crop production
CURRENT_BOUNDARY_SETS = ("SD2013", "SD2014", "SD2020")   # 18-state sets matching current COD-AB states
MEASURE_UNIT = {"Area Planted": "ha", "Area Harvested": "ha", "Quantity Produced": "t", "Yield": "t/ha"}
STAPLE_CEREALS = ("sorghum", "millet")


def crop_rows(df: pd.DataFrame, resolver) -> pd.DataFrame:
    df = df.copy()
    df["boundary_set"] = df.fnid.astype(str).str[:6]
    current = df.boundary_set.isin(CURRENT_BOUNDARY_SETS)
    ms = {n: resolver.adm1(n) for n in df.loc[current, "admin_1"].dropna().unique()}
    df["geographic_id"] = [ms[n].geo_id if c and n in ms else None for n, c in zip(df.admin_1, current)]
    df["geo_match_method"] = [ms[n].method if c and n in ms else "historical_boundary_set"
                              for n, c in zip(df.admin_1, current)]
    df["geographic_level"] = np.where(df.geographic_id.notna(), "adm1", "fewsnet_admin1_historical")
    df["value"] = pd.to_numeric(df.value, errors="coerce")
    df["measure"] = df.indicator
    df["product_slug"] = df["product"].map(slug).str.replace(r"_(in_shell|grain|seed|unspecified)$", "", regex=True)
    df["harvest_year"] = pd.to_datetime(df.period_date).dt.year
    df["season_label"] = df.season_name.fillna("")
    return df


def staple_production_anomaly(prod: pd.DataFrame, years_back: int = 5, min_years: int = 3) -> pd.DataFrame:
    """State sorghum + millet production for each agricultural year and its log ratio to the mean of the previous
    ``years_back`` years. A crop enters a year's comparison only if it is reported in that year AND in at least
    ``min_years`` baseline years, so missing reports are never treated as zero production."""
    p = prod.groupby(["geo_id", "crop", "ag_year"]).t.sum(min_count=1).reset_index().dropna(subset=["t"])
    rows = []
    for (g, crop), s in p.groupby(["geo_id", "crop"]):
        s = s.set_index("ag_year").t.sort_index()
        for y, v in s.items():
            base = s[(s.index < y) & (s.index >= y - years_back)]
            rows.append({"geo_id": g, "crop": crop, "ag_year": y, "t": v,
                         "baseline": base.mean() if len(base) >= min_years else np.nan, "n_base": len(base)})
    r = pd.DataFrame(rows)
    if r.empty:
        return r
    ok = r[r.baseline.notna() & (r.baseline > 0)]
    tot = ok.groupby(["geo_id", "ag_year"]).agg(t=("t", "sum"), baseline=("baseline", "sum"),
                                                crops=("crop", lambda c: "+".join(sorted(c)))).reset_index()
    tot["log_anomaly"] = np.log(tot.t.clip(lower=1) / tot.baseline)
    allp = r.groupby(["geo_id", "ag_year"]).t.sum().rename("t_all").reset_index()
    return allp.merge(tot, on=["geo_id", "ag_year"], how="left")


def normalize_fewsnet_crop():
    snap = _snap("fewsnet_crop_production_sdn")
    resolver = C.GeoResolver()
    df = crop_rows(pd.read_csv(snap.files()[0], low_memory=False), resolver)
    mapped = df.geographic_id.notna()
    hist_states = sorted(df.loc[~mapped & df.boundary_set.isin(CURRENT_BOUNDARY_SETS), "admin_1"].dropna().unique())
    if hist_states:
        C.record_quality("fewsnet_crop_production_sdn", "unmatched_current_states", "warning",
                         f"States on current boundary sets that did not match a p-code: {hist_states}",
                         int((~mapped & df.boundary_set.isin(CURRENT_BOUNDARY_SETS)).sum()))
    C.record_quality("fewsnet_crop_production_sdn", "historical_boundary_sets", "info",
                     f"{int((~mapped).sum())} rows reported on pre-2013 state boundaries (FNID sets "
                     f"{sorted(df.loc[~mapped, 'boundary_set'].unique().tolist())}) are kept with their historical "
                     "names but not attached to current p-codes; pre-2011 rows include present-day South Sudan.",
                     int((~mapped).sum()))
    collected = df.status.eq("Collected") & df.value.notna()
    obs = pd.DataFrame({
        "indicator": "crop_" + df.measure.map(slug) + "__" + df.product_slug,
        "value": df.value.where(collected), "unit": df.measure.map(MEASURE_UNIT).fillna(df.unit),
        "original_value": df.value.astype("string"), "original_unit": df.unit,
        "geographic_id": df.geographic_id,
        "geographic_name": df.geographic_id.map(resolver.name).fillna(df.admin_1),
        "geographic_level": df.geographic_level, "geo_match_method": df.geo_match_method,
        "observation_date": df.period_date, "reporting_period_start": df.start_date,
        "reporting_period_end": df.period_date, "data_nature": C.ESTIMATE,
        "quality_score": np.where(mapped, 0.75, 0.6),
        "missingness_status": np.where(collected, "observed", np.where(df.status.eq("Not Collected"),
                                                                       "not_collected", "missing_in_source")),
        "attributes": [{"product": pr, "production_system": ps, "season": se, "season_year": sy, "fnid": f,
                        "boundary_set": b, "admin_1_reported": a1, "source_organization": so,
                        "source_document": sd, "status": st}
                       for pr, ps, se, sy, f, b, a1, so, sd, st in zip(
                           df["product"], df.crop_production_system, df.season_label, df.season_year, df.fnid,
                           df.boundary_set, df.admin_1, df.source_organization, df.source_document, df.status)]})
    out = C.build_observations(obs, "fewsnet_crop_production_sdn", snap)
    defs = []
    for (meas, pslug, prod), _ in df.groupby(["measure", "product_slug", "product"]):
        defs.append(ind(f"crop_{slug(meas)}__{pslug}", f"{prod} – {meas.lower()} (state)", MEASURE_UNIT.get(meas, ""),
                        "agriculture", "State crop statistics by production system and season (attributes). "
                        "Sum systems and seasons explicitly; never add yields.", None, C.ESTIMATE))
    # state staple-cereal production and its anomaly (input to the cereal_prod_anom feature)
    q = df[mapped & collected & (df.measure == "Quantity Produced") & df.product_slug.isin(STAPLE_CEREALS)]
    prod = pd.DataFrame({"geo_id": q.geographic_id, "crop": q.product_slug, "ag_year": q.harvest_year, "t": q.value})
    anom = staple_production_anomaly(prod)
    return out, defs, {"state_staple_production": anom}


# ======================================================================= Nutrition
def _gam_year(name: str) -> int | None:
    m = re.search(r"(20\d{2})", name)
    return int(m.group(1)) if m else None


def read_gam_sheet(path) -> pd.DataFrame:
    x = pd.read_excel(path, header=None)
    hdr = next(i for i in range(min(10, len(x))) if str(x.iloc[i, 1]).strip().lower() == "pcode")
    d = x.iloc[hdr + 1:, :6].copy()
    d.columns = ["state", "pcode", "locality", "gam", "sam", "mam"]
    d = d[d.pcode.astype(str).str.match(r"^SD\d{5}$")]
    for c in ("gam", "sam", "mam"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def normalize_unicef_gam():
    snap = _snap("unicef_gam_caseload_sdn")
    resolver = C.GeoResolver()
    frames, unmatched = [], []
    for f in snap.manifest["files"]:
        yr = _gam_year(f["filename"]) or _gam_year(f.get("resource_name", ""))
        if yr is None:
            continue
        d = read_gam_sheet(snap.path / f["filename"])
        ms = [resolver.resolve(st, loc, pc) for st, loc, pc in zip(d.state, d.locality, d.pcode)]
        d["geographic_id"] = [m.geo_id if m.level == 2 else None for m in ms]
        d["geo_match_method"] = [m.method for m in ms]
        unmatched += d.loc[d.geographic_id.isna(), "pcode"].astype(str).tolist()
        for col, label in (("gam", "global"), ("sam", "severe"), ("mam", "moderate")):
            frames.append(pd.DataFrame({
                "indicator": f"nutrition_u5_{col}_caseload", "value": d[col], "unit": "children",
                "geographic_id": d.geographic_id, "geographic_name": d.locality.astype(str).str.strip(),
                "geographic_level": np.where(d.geographic_id.notna(), "adm2", "unmatched"),
                "geo_match_method": d.geo_match_method, "observation_date": pd.Timestamp(f"{yr}-01-01"),
                "reporting_period_start": pd.Timestamp(f"{yr}-01-01"),
                "reporting_period_end": pd.Timestamp(f"{yr}-12-31"), "data_nature": C.PLANNING_FIGURE,
                "quality_score": 0.65,
                "attributes": [{"planning_year": yr, "pcode_reported": p, "state_reported": s, "file": f["filename"]}
                               for p, s in zip(d.pcode, d.state)]}))
    if unmatched:
        C.record_quality("unicef_gam_caseload_sdn", "unmatched_pcodes", "warning",
                         f"p-codes not in the current COD-AB: {sorted(set(unmatched))}", len(unmatched))
    out = C.build_observations(pd.concat(frames, ignore_index=True), "unicef_gam_caseload_sdn", snap)
    defs = [ind(f"nutrition_u5_{c}_caseload", f"Children under 5 with {lab} acute malnutrition (caseload estimate)",
                "children", "nutrition", "Nutrition Cluster / UNICEF planning caseload for the year (prevalence × "
                "population, with MUAC screening). A planning figure, not a survey measurement; do not convert to a "
                "rate with another population source.", True, C.PLANNING_FIGURE)
            for c, lab in (("gam", "global"), ("sam", "severe"), ("mam", "moderate"))]
    return out, defs, {}


S3M_INDICATORS = {
    "Child : WHZ < -2": ("s3m_wasting_whz", "Wasting (WHZ < −2), children 6–59 months"),
    "Child : WHZ < -3": ("s3m_severe_wasting_whz", "Severe wasting (WHZ < −3), children 6–59 months"),
    "Child : MUAC < 125 mm (GAM)": ("s3m_gam_muac", "Acute malnutrition by MUAC (< 125 mm), children 6–59 months"),
    "Child : MUAC < 115 mm (SAM)": ("s3m_sam_muac", "Severe acute malnutrition by MUAC (< 115 mm), children"),
    "Child : Oedema": ("s3m_oedema", "Bilateral pitting oedema, children 6–59 months"),
    "Child : HAZ < -2": ("s3m_stunting_haz", "Stunting (HAZ < −2), children 6–59 months"),
    "Child : WAZ < -2": ("s3m_underweight_waz", "Underweight (WAZ < −2), children 6–59 months"),
    "Carer : MUAC < 210 mm (GAM)": ("s3m_carer_muac_lt210", "Carers with MUAC < 210 mm (acute malnutrition)"),
}


# 2018 S3M locality names that the alias/fuzzy matcher cannot resolve: transliteration variants ("Town" =
# Madeinat, "Rural" = Reifi, North/South = Shimal/Janub, Greater = Kubra), keyed by (state p-code, 2018 name).
# Each was checked against the unmatched current localities of the same state. Nertiti is the headquarters of
# West Jebel Marra (Gharb Jabal Marrah).
S3M_CROSSWALK = {
    ("SD12", "Eastern Galabat"): "SD12083", ("SD12", "Elbutana"): "SD12073", ("SD12", "Gedaref Town"): "SD12080",
    ("SD12", "Middle Geddaref"): "SD12081", ("SD12", "Western Galabat"): "SD12078",
    ("SD15", "Ganub Elgazira"): "SD15031", ("SD15", "Greater Medani"): "SD15030", ("SD15", "Sharg El Gezira"): "SD15033",
    ("SD15", "Um Elqura"): "SD15032",
    ("SD08", "El Roseiris"): "SD08107",
    ("SD06", "Central Jebel Mara"): "SD06139", ("SD06", "North Jebel Mara"): "SD06132", ("SD06", "Nertiti"): "SD06131",
    ("SD05", "Ed Dain"): "SD05142",
    ("SD11", "Kassala Town"): "SD11053", ("SD11", "New Halfa"): "SD11052", ("SD11", "Refi North Delta"): "SD11057",
    ("SD11", "Rural Aroma"): "SD11055", ("SD11", "Rural Khashm Elgirba"): "SD11060", ("SD11", "Rural Telkok"): "SD11059",
    ("SD11", "Rural Wad Elhilaiw"): "SD11061", ("SD11", "Rural Western Kassala"): "SD11054",
    ("SD02", "ELkuma"): "SD02116", ("SD02", "El Mahalha"): "SD02117",
    ("SD10", "El Ganab Elawlait"): "SD10069", ("SD10", "Gabaot Elma-aadin"): "SD10067", ("SD10", "Tokar"): "SD10065",
    ("SD03", "Ed Elfursan"): "SD03143", ("SD03", "Es Salam"): "SD03166", ("SD03", "Nyala North"): "SD03164",
    ("SD03", "Nyala South"): "SD03167",
    ("SD07", "Abu Jubaiha"): "SD07088", ("SD07", "Habila"): "SD07103", ("SD07", "Talodi"): "SD07089",
    ("SD04", "Habila"): "SD04122",
    ("SD18", "ElKhiwai"): "SD18105", ("SD18", "Elsunut"): "SD18092", ("SD18", "Es Salam"): "SD18086",
    ("SD18", "Keilik"): "SD18085", ("SD18", "Lagawa"): "SD18102", ("SD18", "Wad Benda"): "SD18029",
    ("SD09", "Es Salam"): "SD09049",
}


def parse_s3m(x: pd.DataFrame) -> pd.DataFrame:
    """Wide S3M results sheet (3 header rows: indicator / type / Estimate-LCL-UCL; one row per locality, a
    '<Name> State' total row after each state's localities, a final 'Sudan' row) → long rows."""
    head = x.iloc[0].astype(str).str.strip()
    kind = x.iloc[2].astype(str).str.strip()
    body = x.iloc[3:].reset_index(drop=True)
    names = body.iloc[:, 0].astype(str).str.strip()
    # assign each locality the state total row that follows it
    state_for, pending = [], []
    for n in names:
        if re.search(r"\bstate$", n, re.I):
            state_for += [n] * (len(pending) + 1)
            pending = []
        elif n.lower() == "sudan":
            state_for += [None] * (len(pending) + 1)
            pending = []
        else:
            pending.append(n)
    state_for += [None] * len(pending)
    rows = []
    for label, (indicator, _) in S3M_INDICATORS.items():
        cols = {k: i for i, (h, k) in enumerate(zip(head, kind)) if h == label}
        if "Estimate" not in cols:
            log.warning("S3M: indicator %r not found", label)
            continue
        for r, (n, st) in enumerate(zip(names, state_for)):
            level = "adm0" if n.lower() == "sudan" else ("adm1" if re.search(r"\bstate$", n, re.I) else "adm2")
            rows.append({"indicator": indicator, "location": n,
                         "state": re.sub(r"\s*state$", "", st, flags=re.I) if st else None, "level": level,
                         "value": pd.to_numeric(body.iloc[r, cols["Estimate"]], errors="coerce"),
                         "lcl": pd.to_numeric(body.iloc[r, cols.get("95%.LCL", cols["Estimate"])], errors="coerce"),
                         "ucl": pd.to_numeric(body.iloc[r, cols.get("95%.UCL", cols["Estimate"])], errors="coerce")})
    return pd.DataFrame(rows)


def normalize_s3m():
    snap = _snap("s3m_ii_sdn_2018")
    resolver = C.GeoResolver()
    x = pd.read_excel(snap.files()[0], sheet_name="S3M II results", header=None)
    d = parse_s3m(x)
    ms = []
    for lvl, loc, st in zip(d.level, d.location, d.state):
        if lvl == "adm0":
            ms.append(C.GeoMatch("SD", 0, "pcode", None, 1.0))
        elif lvl == "adm1":
            ms.append(resolver.adm1(re.sub(r"\s*state$", "", loc, flags=re.I)))
        else:
            m = resolver.resolve(st, loc)
            if m.level != 2:
                a1 = resolver.adm1(st).geo_id
                g = S3M_CROSSWALK.get((a1, loc))
                m = C.GeoMatch(g, 2, "manual_crosswalk", a1, 0.95) if g in resolver.valid else \
                    C.GeoMatch(None, None, "unmatched", a1, 0.0)
            ms.append(m)
    d["geographic_id"] = [m.geo_id for m in ms]
    d["geo_match_method"] = [m.method for m in ms]
    d["geographic_level"] = np.where(d.geographic_id.isna(), "s3m_2018_locality", d.level)
    un = d[(d.level == "adm2") & d.geographic_id.isna()].location.unique()
    C.record_quality("s3m_ii_sdn_2018", "locality_name_match", "pass" if len(un) == 0 else "warning",
                     f"{d[d.level == 'adm2'].location.nunique() - len(un)} of {d[d.level == 'adm2'].location.nunique()} "
                     f"2018 localities matched to current p-codes ({int((d[d.level == 'adm2'].drop_duplicates('location').geo_match_method == 'manual_crosswalk').sum())} via the documented manual crosswalk, the rest by alias or fuzzy name match)"
                     + (f"; unmatched (kept without p-code): {sorted(un.tolist())}" if len(un) else ""), len(un))
    dup = d[(d.level == "adm2") & d.geographic_id.notna()].groupby("geographic_id").location.nunique()
    if (dup > 1).any():
        C.record_quality("s3m_ii_sdn_2018", "several_2018_localities_one_pcode", "warning",
                         f"p-codes receiving more than one 2018 locality: {dup[dup > 1].index.tolist()}", int((dup > 1).sum()))
    q = 0.85 + np.array([-0.05 if m == "manual_crosswalk" else C.quality_from_match(m) for m in d.geo_match_method])
    obs = pd.DataFrame({
        "indicator": d.indicator, "value": d.value, "unit": "%", "geographic_id": d.geographic_id,
        "geographic_name": d.location, "geographic_level": d.geographic_level, "geo_match_method": d.geo_match_method,
        "observation_date": pd.Timestamp("2018-01-01"), "reporting_period_start": pd.Timestamp("2018-01-01"),
        "reporting_period_end": pd.Timestamp("2018-12-31"), "data_nature": C.OBSERVED, "quality_score": q,
        "confidence_level": "95% interval in attributes",
        "attributes": [{"ci95_low": lo, "ci95_high": hi, "state_2018": st, "survey": "S3M II (2018)",
                        "baseline": "pre-war"} for lo, hi, st in zip(d.lcl, d.ucl, d.state)]})
    out = C.build_observations(obs, "s3m_ii_sdn_2018", snap)
    defs = [ind(i, lab, "%", "nutrition", "S3M II 2018 survey estimate (pre-war baseline) with 95% interval in "
                "attributes. Not a current measurement.", True, C.OBSERVED) for i, lab in S3M_INDICATORS.values()]
    return out, defs, {}


NORMALIZERS = {
    "asap_cropland_sdn": normalize_asap,
    "fewsnet_crop_production_sdn": normalize_fewsnet_crop,
    "unicef_gam_caseload_sdn": normalize_unicef_gam,
    "s3m_ii_sdn_2018": normalize_s3m,
}
