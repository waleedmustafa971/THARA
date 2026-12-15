"""Dataset-specific normalisers → unified observation schema.

Each normaliser reads ONLY from the latest raw snapshot of its dataset, never
modifies raw files, and returns (observations, indicator_definitions, extra_tables).
"""
from __future__ import annotations

import json
import logging
import re
import zipfile

import numpy as np
import pandas as pd

from thara.geo.build import add_aliases_from_crosswalk
from thara.normalize import common as C
from thara.storage import db, raw

log = logging.getLogger(__name__)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")


def _snap(dataset_id: str) -> raw.Snapshot:
    s = raw.latest_snapshot(dataset_id)
    if s is None:
        raise RuntimeError(f"{dataset_id}: no raw snapshot; run ingestion")
    return s


def _geo_cols(df: pd.DataFrame, matches: list[C.GeoMatch], names, level_label=None) -> pd.DataFrame:
    df["geographic_id"] = [m.geo_id for m in matches]
    df["geographic_name"] = list(names)
    df["geo_match_method"] = [m.method for m in matches]
    if level_label is not None:
        df["geographic_level"] = level_label
    else:
        df["geographic_level"] = [{0: "adm0", 1: "adm1", 2: "adm2"}.get(m.level, "unmatched") for m in matches]
    return df


def ind(indicator, label, unit, domain, description="", higher_is_worse=None, data_nature=C.OBSERVED):
    return dict(indicator=indicator, label=label, unit=unit, domain=domain, description=description,
                higher_is_worse=higher_is_worse, data_nature=data_nature)


# --------------------------------------------------------------------------- IPC
IPC_PHASE_LABEL = {"1": "Minimal", "2": "Stressed", "3": "Crisis", "4": "Emergency", "5": "Catastrophe/Famine"}


def derived_area_phase(shares: dict[int, float]) -> int | None:
    """IPC area classification heuristic ("20% rule"): the most severe phase such that
    ≥20 % of the population is in that phase or worse. Returns None when shares are
    missing. THIS IS A THARA DERIVATION, NOT AN OFFICIAL IPC CLASSIFICATION; official
    classifications also weigh contributing-factor evidence and may differ.
    """
    if not shares or any(pd.isna(shares.get(p)) for p in range(1, 6)):
        return None
    cum = 0.0
    for p in range(5, 0, -1):
        cum += shares[p]
        if cum >= 0.20 - 1e-9:
            return p
    return 1


_POP_GROUP = re.compile(r"\b(idps?|refugees?|camp|returnees?)\b", re.I)


def composite_components(resolver, adm1_name, area) -> dict:
    """IPC areas that combine several localities ("Melit, Um kadadah") or are population
    groups ("Tawila IDPs") cannot be mapped to a single locality. Returns the component
    localities that can be identified, and the area type. Never used to invent coverage:
    components are reported as 'analysed as part of a multi-locality group'."""
    if _POP_GROUP.search(area):
        return {"area_type": "population_group (IDPs/refugees)", "component_geo_ids": []}
    if re.search(r"\b(urban)\b", area, re.I):
        base = re.sub(r"\burban\b", "", area, flags=re.I).strip()
        m = resolver.resolve(adm1_name, base)
        return {"area_type": "urban_subarea", "component_geo_ids": [m.geo_id] if m.geo_id else []}
    parts = [p.strip() for p in re.split(r",|&|\band\b|/", area) if p.strip()]
    ids = []
    for p in parts:
        p = re.sub(r"\(\d+\)|\brural\b|\bgreater\b", "", p, flags=re.I).strip()
        m = resolver.resolve(adm1_name, p)
        if m.geo_id:
            ids.append(m.geo_id)
    kind = "multi_locality_group" if len(parts) > 1 else "sub_or_non_cod_area"
    return {"area_type": kind, "component_geo_ids": sorted(set(ids)), "n_named_components": len(parts)}


def normalize_ipc():
    snap = _snap("ipc_sdn")
    resolver = C.GeoResolver()
    # Register HAPI's IPC-area→p-code crosswalk as aliases (authoritative mapping)
    hsnap = raw.latest_snapshot("hapi_food_security")
    cross = pd.DataFrame()
    if hsnap:
        h = pd.read_csv(hsnap.files()[0], low_memory=False)
        cross = h[h.admin_level == 2][["provider_admin1_name", "provider_admin2_name", "admin1_code",
                                       "admin2_code"]].drop_duplicates()
        add_aliases_from_crosswalk(cross.rename(columns={"provider_admin2_name": "alias",
                                                         "admin2_code": "geo_id"}).assign(level=2),
                                   "hapi_crosswalk")
        resolver = C.GeoResolver()
    hapi_map = {(r.provider_admin1_name, r.provider_admin2_name): r.admin2_code for r in cross.itertuples()}

    frames = []
    for fname, level in (("ipc_sdn_area_long", "area"), ("ipc_sdn_level1_long", "adm1"),
                         ("ipc_sdn_national_long", "adm0")):
        df = pd.read_csv(snap.file(fname))
        df["analysis_date"] = pd.to_datetime(df["Date of analysis"], format="%b %Y", errors="coerce")
        if level == "area":
            ms = []
            for a1, a2 in zip(df["Level 1"], df["Area"]):
                if (a1, a2) in hapi_map and hapi_map[(a1, a2)] in resolver.valid:
                    g = hapi_map[(a1, a2)]
                    ms.append(C.GeoMatch(g, 2, "hapi_crosswalk", resolver.units.loc[g, "adm1_id"], 1.0))
                else:
                    ms.append(resolver.resolve(a1, a2))
            df = _geo_cols(df, ms, df["Area"])
            df.loc[df.geographic_level == "unmatched", "geographic_level"] = "ipc_area"
            df["adm1_hint"] = [m.adm1_id for m in ms]
            comp = {}
            for a1, a2, m in zip(df["Level 1"], df["Area"], ms):
                if m.geo_id is None and (a1, a2) not in comp:
                    comp[(a1, a2)] = composite_components(resolver, a1, a2)
            df["components"] = [comp.get((a1, a2)) for a1, a2 in zip(df["Level 1"], df["Area"])]
        elif level == "adm1":
            ms = [resolver.resolve(a1) for a1 in df["Level 1"]]
            df = _geo_cols(df, ms, df["Level 1"])
            df["adm1_hint"] = [m.adm1_id for m in ms]
        else:
            df = _geo_cols(df, [C.GeoMatch("SD", 0, "pcode", None, 1)] * len(df), ["Sudan"] * len(df))
            df["adm1_hint"] = None
        df["level_file"] = level
        keycols = ["Date of analysis", "Validity period", "Phase"] + (["Level 1"] if "Level 1" in df else []) + \
            (["Area"] if "Area" in df else [])
        df["part"] = df.groupby(keycols).cumcount()
        nparts = df.groupby(keycols)["part"].transform("max") + 1
        if (nparts > 1).any():
            C.record_quality("ipc_sdn", f"multi_part_{level}", "info",
                             f"{int((df.part > 0).sum())} {level} rows are additional parts of the same named unit "
                             "(e.g. North Darfur Jan 2026 published as two partitions). Kept separately with "
                             "attributes.part; the unit total is their sum.", int((nparts > 1).sum()))
        df["nparts"] = nparts
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["period"] = df["Validity period"].str.strip().str.lower()
    df["data_nature"] = np.where(df["period"] == "current", C.OFFICIAL_ASSESSMENT, C.OFFICIAL_PROJECTION)

    # Coverage of each published unit-period. IPC's "all" row carries the unit's total population
    # even when only part of it (or none) was classified — e.g. the Jan 2026 first projection
    # classified 8.29M of 47.5M people and publishes zeros in every phase for unprojected areas,
    # with Percentage computed over the total. Zeros there mean "not analysed", never "0 %".
    df["ukey"] = df[["Date of analysis", "Validity period", "level_file"]].astype(str).agg("|".join, axis=1) + "|" + \
        df.get("Level 1", pd.Series("", index=df.index)).fillna("").astype(str) + "|" + \
        df.get("Area", pd.Series("", index=df.index)).fillna("").astype(str) + "|" + df["part"].astype(str)
    is_phase = df.Phase.astype(str).isin(list("12345"))
    classified = df[is_phase].groupby("ukey").Number.sum()
    published_all = df[df.Phase.astype(str) == "all"].groupby("ukey").Number.sum()
    df["classified_pop"] = df.ukey.map(classified)
    df["published_all"] = df.ukey.map(published_all)
    df["coverage"] = np.select(
        [df.classified_pop.fillna(0) <= 0, df.classified_pop < 0.98 * df.published_all],
        ["not_analysed", "partial"], "full")
    n_na = df[df.coverage == "not_analysed"].ukey.nunique()
    n_part = df[df.coverage == "partial"].ukey.nunique()
    if n_na or n_part:
        C.record_quality("ipc_sdn", "ipc_partial_classification", "info",
                         f"{n_na} unit-periods published with zero population in every phase (not analysed → "
                         f"stored as missing, not 0 %); {n_part} unit-periods only partly classified (shares "
                         "recomputed over the classified population; published 'all' kept in attributes).",
                         int(n_na + n_part))

    rows = []
    phase_key = {"all": "ipc_population_analyzed", "3+": "ipc_phase3plus"}
    for r in df.to_dict("records"):
        ph = str(r["Phase"])
        base = phase_key.get(ph, f"ipc_phase{ph}")
        common = dict(geographic_id=r["geographic_id"], geographic_name=r["geographic_name"],
                      geographic_level=r["geographic_level"], geo_match_method=r["geo_match_method"],
                      observation_date=r["From"], reporting_period_start=r["From"], reporting_period_end=r["To"],
                      publication_date=r["analysis_date"], data_nature=r["data_nature"],
                      quality_score=1.0 + C.quality_from_match(r["geo_match_method"]),
                      attributes={"analysis": r["Date of analysis"], "validity_period": r["period"],
                                  "adm1_id": r["adm1_hint"],
                                  "adm1_name": r.get("Level 1") if r["level_file"] != "adm0" else None,
                                  "publication_date_precision": "month"})
        if isinstance(r.get("components"), dict):
            common["attributes"].update(r["components"])
        if r["nparts"] > 1:
            common["attributes"].update(part=int(r["part"]), n_parts=int(r["nparts"]))
        cov = r["coverage"]
        common["attributes"]["classification_coverage"] = cov
        if cov != "full":
            common["attributes"]["published_all_population"] = r["published_all"]
        if cov == "not_analysed":
            common["missingness_status"] = "not_analysed"
            common["attributes"]["published_value"] = r["Number"]
            names = [base] if base == "ipc_population_analyzed" else [f"{base}_population", f"{base}_share"]
            for nm in names:
                rows.append({**common, "indicator": nm, "value": None,
                             "unit": "share (0-1)" if nm.endswith("_share") else "persons"})
            continue
        if base == "ipc_population_analyzed":
            # population actually classified (equals the published "all" figure when coverage is full)
            rows.append({**common, "indicator": base, "value": r["classified_pop"], "unit": "persons"})
        else:
            rows.append({**common, "indicator": f"{base}_population", "value": r["Number"], "unit": "persons"})
            if cov == "partial":
                share = r["Number"] / r["classified_pop"]
                attrs = {**common["attributes"], "share_basis": "recomputed over classified population",
                         "published_percentage": r["Percentage"]}
                rows.append({**common, "attributes": attrs, "indicator": f"{base}_share", "value": share,
                             "unit": "share (0-1)"})
            else:
                rows.append({**common, "indicator": f"{base}_share", "value": r["Percentage"],
                             "unit": "share (0-1)"})
    obs = pd.DataFrame(rows)

    # Derived 20%-rule phase per (analysis, period, unit)
    sh = obs[obs.indicator.str.match(r"ipc_phase[1-5]_share")].copy()
    sh["p"] = sh.indicator.str.extract(r"ipc_phase(\d)").astype(int)
    sh["akey"] = sh["attributes"].map(lambda a: (a["analysis"], a["validity_period"]))
    der = []
    for (gname, gid, start, end, akey), g in sh.groupby(
            ["geographic_name", "geographic_id", "reporting_period_start", "reporting_period_end", "akey"],
            dropna=False):
        shares = dict(zip(g.p, g.value))
        ph = derived_area_phase(shares)
        first = g.iloc[0]
        der.append({**{k: first[k] for k in ("geographic_id", "geographic_name", "geographic_level",
                                               "geo_match_method", "observation_date",
                                               "reporting_period_start", "reporting_period_end",
                                               "publication_date", "quality_score")},
                    "indicator": "ipc_area_phase_derived", "value": ph, "unit": "IPC phase (1-5)",
                    "data_nature": C.DERIVED,
                    "missingness_status": "observed" if ph else "missing_in_source",
                    "attributes": {**first["attributes"], "rule": "IPC 20% rule applied by THARA; not official",
                                   "source_nature": first["data_nature"]}})
    obs = pd.concat([obs, pd.DataFrame(der)], ignore_index=True)

    # Official overall area phase (latest analysis only) from the IPC GeoJSON
    gj = json.loads(snap.file("ipc_sdn.geojson").read_text(encoding="utf-8"))
    area_rows = df[df.level_file == "area"]
    p3 = area_rows[area_rows.Phase.astype(str) == "3"]
    off = []
    period_of = {"C": "current", "P": "first projection", "A": "second projection"}
    unmatched = []
    for f in gj["features"]:
        pr = f["properties"]
        title, pop3 = pr.get("title"), pr.get("phase3_population")
        # match only within the validity period the feature declares (C/P/A) and the latest analysis;
        # population equality alone is ambiguous across current/projection rows
        per = period_of.get(pr.get("ipc_period"))
        pool = p3[(p3.Area == title) & ((p3.period == per) if per else True)]
        pool = pool[pool.analysis_date == pool.analysis_date.max()]
        cand = pool[pool.Number == pop3]
        if cand.empty:
            cand = pool
        if cand.empty:
            unmatched.append(title)
            continue
        c = cand.sort_values("analysis_date").iloc[-1]
        conf = {1: "low (*)", 2: "medium (**)", 3: "high (***)"}.get(pr.get("confidence_level"), "not_reported")
        phase = pr.get("overall_phase")
        classified = phase in (1, 2, 3, 4, 5)
        off.append(dict(indicator="ipc_area_phase_official", value=phase if classified else None,
                        missingness_status="observed" if classified else "not_classified",
                        unit="IPC phase (1-5)", geographic_id=c.geographic_id, geographic_name=title,
                        geographic_level=c.geographic_level, geo_match_method=c.geo_match_method,
                        observation_date=c.From, reporting_period_start=c.From, reporting_period_end=c.To,
                        publication_date=c.analysis_date, data_nature=c.data_nature,
                        confidence_level=conf, quality_score=1.0 + C.quality_from_match(c.geo_match_method),
                        attributes={"analysis": c["Date of analysis"], "validity_period": c.period,
                                    "adm1_id": c.adm1_hint, "adm1_name": c["Level 1"],
                                    "ipc_period_code": pr.get("ipc_period"), "aar_id": pr.get("aar_id"),
                                    "admin_type": pr.get("admin_type"),
                                    "prolonged_crisis": pr.get("prolonged_crisis"),
                                    **(c["components"] if isinstance(c.get("components"), dict) else {})}))
    C.record_quality("ipc_sdn", "official_phase_geojson_match", "pass" if not unmatched else "warning",
                     f"{len(off)} of {len(gj['features'])} IPC GeoJSON features matched to published areas"
                     + (f"; unmatched: {unmatched[:20]}" if unmatched else ""), len(unmatched))
    obs = pd.concat([obs, pd.DataFrame(off)], ignore_index=True)
    obs["original_value"] = obs["value"].astype("string")
    obs["original_unit"] = obs["unit"]
    out = C.build_observations(obs, "ipc_sdn", snap)

    defs = [ind("ipc_population_analyzed", "Population analysed (IPC)", "persons", "food_security",
                "Total population covered by the IPC analysis for the unit/period.", None, C.OFFICIAL_ASSESSMENT)]
    for p in "12345":
        defs += [ind(f"ipc_phase{p}_population", f"Population in IPC Phase {p} ({IPC_PHASE_LABEL[p]})",
                     "persons", "food_security", "", p in "345", C.OFFICIAL_ASSESSMENT),
                 ind(f"ipc_phase{p}_share", f"Share in IPC Phase {p}", "share (0-1)", "food_security", "",
                     p in "345", C.OFFICIAL_ASSESSMENT)]
    defs += [ind("ipc_phase3plus_population", "Population in IPC Phase 3+", "persons", "food_security",
                 "Population in Crisis or worse.", True, C.OFFICIAL_ASSESSMENT),
             ind("ipc_phase3plus_share", "Share in IPC Phase 3+", "share (0-1)", "food_security", "", True,
                 C.OFFICIAL_ASSESSMENT),
             ind("ipc_area_phase_official", "Official IPC area phase", "IPC phase (1-5)", "food_security",
                 "Overall area classification published by the IPC (latest analysis only).", True,
                 C.OFFICIAL_ASSESSMENT),
             ind("ipc_area_phase_derived", "Area phase via 20% rule (THARA-derived)", "IPC phase (1-5)",
                 "food_security", "Most severe phase with ≥20% of population in that phase or worse, computed "
                 "by THARA from published phase shares. Not an official IPC classification.", True, C.DERIVED)]
    # Reconciliation report
    recon = out[out.geographic_level.isin(["adm2", "ipc_area"])].drop_duplicates("geographic_name")
    return out, defs, {"geo_reconciliation": recon[["geographic_name", "geographic_id", "geo_match_method",
                                                      "geographic_level"]]}


# ----------------------------------------------------------------------- FEWS NET
def normalize_fewsnet():
    snap = _snap("fewsnet_ipc_sdn")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.files()[0], low_memory=False)
    df["full"] = df["geographic_unit_full_name"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    parts = df["full"].str.split(",")
    ms, names = [], []
    for ut, p in zip(df.unit_type, parts):
        p = [x.strip() for x in p]
        if p and p[-1].lower() == "sudan":
            p = p[:-1]
        state = p[-1] if len(p) >= 2 else None
        loc = p[-2] if len(p) >= 2 else None
        if ut == "idp_camp" or state is None:
            m = C.GeoMatch(None, None, "unmatched")
        else:
            m = resolver.resolve(state, loc)
            if m.geo_id is None and len(p) >= 3:
                m2 = resolver.resolve(state, p[-3])
                m = m2 if m2.geo_id else m
            if m.geo_id is None and m.adm1_id:
                m = C.GeoMatch(None, None, "matched_state_only", m.adm1_id, 0.5)
        ms.append(m)
    df["geographic_id"] = [m.geo_id for m in ms]
    df["adm1_hint"] = [m.adm1_id for m in ms]
    df["geo_match_method"] = [m.method for m in ms]
    df["geographic_name"] = df["geographic_unit_name"].astype(str).str.strip()
    df["geographic_level"] = "fewsnet_unit"
    valid = df["value"].isin([1, 2, 3, 4, 5])
    df["missingness_status"] = np.where(valid, "observed", "not_classified")
    df["v"] = df["value"].where(valid)
    df["data_nature"] = np.where(df.scenario == "CS", C.IPC_COMPATIBLE, C.IPC_COMPATIBLE_PROJECTION)
    obs = pd.DataFrame({
        "indicator": "fewsnet_phase", "value": df["v"], "unit": "IPC-compatible phase (1-5)",
        "original_value": df["value"].astype("string"), "original_unit": df["classification_scale"],
        "geographic_id": df.geographic_id, "geographic_name": df.geographic_name,
        "geographic_level": df.geographic_level, "geo_match_method": df.geo_match_method,
        "observation_date": df.projection_start, "reporting_period_start": df.projection_start,
        "reporting_period_end": df.projection_end, "publication_date": df.reporting_date,
        "data_nature": df.data_nature, "missingness_status": df.missingness_status,
        "quality_score": 0.9 + np.array([C.quality_from_match(m) for m in df.geo_match_method]),
    })
    obs["attributes"] = [
        {"fnid": f, "unit_type": u, "scenario": s, "scenario_name": sn, "full_name": fn,
         "adm1_id": a1, "allowing_for_assistance": bool(aa), "source_document": sd}
        for f, u, s, sn, fn, a1, aa, sd in zip(df.fnid, df.unit_type, df.scenario, df.scenario_name, df.full,
                                               df.adm1_hint, df.is_allowing_for_assistance, df.source_document)]
    out = C.build_observations(obs, "fewsnet_ipc_sdn", snap)
    defs = [ind("fewsnet_phase", "FEWS NET IPC-compatible phase", "phase (1-5)", "food_security",
                "FEWS NET area classification (CS=current, ML1/ML2=projections). IPC-compatible, not an "
                "official IPC classification.", True, C.IPC_COMPATIBLE)]
    return out, defs, {}


# ------------------------------------------------------------------- WFP prices
def _qty(unit: str) -> tuple[float | None, str]:
    m = re.match(r"^\s*([\d.]+)?\s*(KG|L|G|Unit|Head|USD/LCU)\s*$", str(unit), re.I)
    if not m:
        return None, str(unit)
    q = float(m.group(1)) if m.group(1) else 1.0
    base = m.group(2).upper()
    if base == "G":
        return q / 1000, "KG"
    return q, base


def _markets_point_in_polygon(df) -> dict:
    """Assign markets to COD localities from their published coordinates."""
    import geopandas as gpd
    from thara.config import settings
    adm2 = gpd.read_file(settings.processed_dir / "geo" / "sdn_adm2.geojson")[["adm2_pcode", "geometry"]]
    mk = df.drop_duplicates("market_id")[["market_id", "latitude", "longitude"]].copy()
    mk["latitude"] = pd.to_numeric(mk.latitude, errors="coerce")
    mk["longitude"] = pd.to_numeric(mk.longitude, errors="coerce")
    mk = mk.dropna()
    pts = gpd.GeoDataFrame(mk, geometry=gpd.points_from_xy(mk.longitude, mk.latitude), crs=4326)
    j = gpd.sjoin(pts, adm2, how="left", predicate="within")
    return {int(m): p for m, p in zip(j.market_id, j.adm2_pcode) if isinstance(p, str)}


def normalize_wfp_prices():
    snap = _snap("wfp_food_prices_sdn")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.file("food_prices"), low_memory=False)
    df = df[df["date"].astype(str).str.match(r"\d{4}-\d{2}-\d{2}")]  # drop HXL tag row if present
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["usdprice"] = pd.to_numeric(df["usdprice"], errors="coerce")
    pip = _markets_point_in_polygon(df)
    ms = [resolver.resolve(a1, a2) for a1, a2 in zip(df.admin1, df.admin2)]
    name_adm2 = [m.geo_id if m.level == 2 else None for m in ms]
    df["adm2_id"] = [pip.get(mid) or n for mid, n in zip(df.market_id, name_adm2)]
    df["geo_match_method"] = ["point_in_polygon" if pip.get(mid) else m.method for mid, m in zip(df.market_id, ms)]
    df["adm1_id"] = [resolver.units.loc[a2, "adm1_id"] if a2 else m.adm1_id for a2, m in zip(df.adm2_id, ms)]
    conflicts = {mid for mid, n in zip(df.market_id, name_adm2) if pip.get(mid) and n and pip[mid] != n}
    if conflicts:
        C.record_quality("wfp_food_prices_sdn", "market_name_vs_coordinate_conflict", "warning",
                         f"{len(conflicts)} market(s) whose admin2 name match differs from the point-in-polygon "
                         f"locality; coordinates used. market_ids={sorted(conflicts)}", len(conflicts))
    q = df["unit"].map(_qty)
    df["qty"] = [x[0] for x in q]
    df["base_unit"] = [x[1] for x in q]
    df["price_per_unit"] = df["price"] / df["qty"]
    df["usd_per_unit"] = df["usdprice"] / df["qty"]
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").dt.to_timestamp()
    is_fx = df.commodity.str.contains("Exchange rate", case=False)
    df["indicator"] = np.where(
        is_fx, "exchange_rate_unofficial",
        "price_" + df.commodity.map(slug) + "_" + df.pricetype.str.lower())
    unit_lbl = np.where(is_fx, "SDG per USD", "SDG/" + df.base_unit.str.lower())
    common = dict(geographic_id=df.adm2_id.fillna(df.adm1_id), geographic_name=df.market,
                  geographic_level="market", geo_match_method=df.geo_match_method,
                  observation_date=df.month, reporting_period_start=df.month,
                  reporting_period_end=df.month + pd.offsets.MonthEnd(0), data_nature=C.OBSERVED,
                  quality_score=0.85 + np.array([C.quality_from_match(m) for m in df.geo_match_method]))
    attrs = [{"market_id": int(mid), "market": mk, "commodity": cm, "pricetype": pt, "adm1_id": a1,
              "adm2_id": a2, "priceflag": pf, "category": cat}
             for mid, mk, cm, pt, a1, a2, pf, cat in zip(df.market_id, df.market, df.commodity, df.pricetype,
                                                          df.adm1_id, df.adm2_id, df.priceflag, df.category)]
    sdg = pd.DataFrame({**common, "indicator": df.indicator, "value": df.price_per_unit, "unit": unit_lbl,
                        "original_value": df.price.astype("string"), "original_unit": "SDG/" + df.unit,
                        "attributes": attrs})
    usd = pd.DataFrame({**common, "indicator": df.indicator + "_usd", "value": df.usd_per_unit,
                        "unit": "USD/" + df.base_unit.str.lower(), "original_value": df.usdprice.astype("string"),
                        "original_unit": "USD/" + df.unit, "attributes": attrs})[~is_fx.values]
    obs = pd.concat([sdg, usd], ignore_index=True)
    out = C.build_observations(obs, "wfp_food_prices_sdn", snap)
    defs = []
    for (indicator, cm, pt), g in df.groupby(["indicator", "commodity", "pricetype"]):
        u = g.base_unit.iloc[0].lower()
        if indicator == "exchange_rate_unofficial":
            defs.append(ind(indicator, "Unofficial (parallel) exchange rate", "SDG per USD", "markets",
                            "Parallel market rate reported by WFP.", True))
            continue
        defs.append(ind(indicator, f"{cm} – {pt.lower()} price", f"SDG/{u}", "markets",
                        f"Nominal {pt.lower()} price normalised per {u}.", True))
        defs.append(ind(indicator + "_usd", f"{cm} – {pt.lower()} price (USD)", f"USD/{u}", "markets",
                        "WFP-converted USD price per unit.", True))
    mk = df[["date", "month", "market_id", "market", "latitude", "longitude", "admin1", "admin2", "adm1_id",
             "adm2_id", "geo_match_method", "category", "commodity", "pricetype", "unit", "qty", "base_unit",
             "price", "usdprice", "price_per_unit", "usd_per_unit", "priceflag", "currency"]].copy()
    return out, defs, {"market_prices": mk}


# ------------------------------------------------------------ Rainfall / NDVI
_VERSION_Q = {"final": 0.85, "prelim": 0.75}


def _merge_duplicate_polygons(df, value_cols, dataset_id):
    """WFP publishes some p-codes as several polygons (distinct adm_id). Combine them with an
    n_pixels-weighted mean, which is exact for area means; the rows are not duplicates."""
    dup = df.duplicated(["PCODE", "date"], keep=False)
    if not dup.any():
        return df
    d = df[dup].copy()
    w = d["n_pixels"].fillna(0)
    agg = {"n_pixels": d.groupby(["PCODE", "date"])["n_pixels"].sum()}
    for c in value_cols:
        num = (d[c] * w).groupby([d.PCODE, d.date]).sum(min_count=1)
        den = w.where(d[c].notna()).groupby([d.PCODE, d.date]).sum()
        agg[c] = num / den.replace(0, np.nan)
    merged = pd.DataFrame(agg).reset_index()
    first = d.drop_duplicates(["PCODE", "date"]).drop(columns=value_cols + ["n_pixels"])
    merged = first.merge(merged, on=["PCODE", "date"])
    C.record_quality(dataset_id, "multi_polygon_pcodes", "info",
                     f"p-codes {sorted(d.PCODE.unique().tolist())} are published as multiple polygons; merged with "
                     "pixel-weighted means.", int(dup.sum()))
    return pd.concat([df[~dup], merged[df.columns]], ignore_index=True)


def normalize_rainfall():
    snap = _snap("wfp_rainfall_sdn")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.files()[0], low_memory=False)
    df = df[df["date"].astype(str).str.match(r"\d{4}-")].copy()
    for c in ("rfh", "rfh_avg", "r1h", "r1h_avg", "r3h", "r3h_avg", "rfq", "r1q", "r3q", "n_pixels"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["date"] = pd.to_datetime(df["date"])
    df = _merge_duplicate_polygons(df, ["rfh", "rfh_avg", "r1h", "r1h_avg", "r3h", "r3h_avg", "rfq", "r1q", "r3q"],
                                   "wfp_rainfall_sdn")
    excluded_forecast = int((~df.version.isin(_VERSION_Q)).sum())
    df = df[df.version.isin(_VERSION_Q)]  # CHIRPS-GEFS forecasts are not observations
    dek = df.copy()
    m = df[df.date.dt.day == 21].copy()   # last dekad: r1h ≈ monthly total, r3h = 3-month total
    m["month"] = m.date.dt.to_period("M").dt.to_timestamp()
    m["mend"] = m.month + pd.offsets.MonthEnd(0)
    m["m3start"] = m.month - pd.offsets.MonthBegin(2)
    ms = {pc: resolver.resolve(pcode=pc) for pc in m.PCODE.unique()}
    m["geographic_id"] = m.PCODE.map(lambda p: ms[p].geo_id)
    m["geographic_level"] = m.PCODE.map(lambda p: {1: "adm1", 2: "adm2"}.get(ms[p].level, "unmatched"))
    m["geo_match_method"] = m.PCODE.map(lambda p: ms[p].method)
    m["geographic_name"] = m.geographic_id.map(resolver.name)
    m["q"] = m.version.map(_VERSION_Q)
    frames = []
    for col, indicator, unit, start in (("r1h", "rainfall_1m_mm", "mm", "month"),
                                        ("r1h_avg", "rainfall_1m_lta_mm", "mm", "month"),
                                        ("r1q", "rainfall_1m_pct_normal", "% of LTA", "month"),
                                        ("r3h", "rainfall_3m_mm", "mm", "m3start"),
                                        ("r3h_avg", "rainfall_3m_lta_mm", "mm", "m3start"),
                                        ("r3q", "rainfall_3m_pct_normal", "% of LTA", "m3start")):
        sub = m[m[col].notna()]
        frames.append(pd.DataFrame({
            "indicator": indicator, "value": sub[col], "unit": unit, "geographic_id": sub.geographic_id,
            "geographic_name": sub.geographic_name, "geographic_level": sub.geographic_level,
            "geo_match_method": sub.geo_match_method, "observation_date": sub.month,
            "reporting_period_start": sub[start], "reporting_period_end": sub.mend,
            "data_nature": C.SATELLITE_ESTIMATE if "lta" not in indicator else C.DERIVED,
            "quality_score": sub.q, "attributes": sub.version.map(lambda v: {"chirps_version": v})}))
    obs = pd.concat(frames, ignore_index=True)
    out = C.build_observations(obs, "wfp_rainfall_sdn", snap)
    defs = [ind("rainfall_1m_mm", "Rainfall, 1-month total (CHIRPS)", "mm", "environment",
                "Sum of the 3 dekads ending in the month.", False, C.SATELLITE_ESTIMATE),
            ind("rainfall_1m_lta_mm", "Rainfall 1-month long-term average", "mm", "environment",
                "WFP LTA 1989-2018 for the same calendar period.", None, C.DERIVED),
            ind("rainfall_1m_pct_normal", "Rainfall, 1-month, % of normal", "% of LTA", "environment",
                "100 = long-term average; <100 drier than normal.", False, C.SATELLITE_ESTIMATE),
            ind("rainfall_3m_mm", "Rainfall, 3-month total (CHIRPS)", "mm", "environment", "", False,
                C.SATELLITE_ESTIMATE),
            ind("rainfall_3m_lta_mm", "Rainfall 3-month long-term average", "mm", "environment", "", None,
                C.DERIVED),
            ind("rainfall_3m_pct_normal", "Rainfall, 3-month, % of normal", "% of LTA", "environment", "",
                False, C.SATELLITE_ESTIMATE)]
    dek_out = dek[["date", "adm_level", "PCODE", "n_pixels", "rfh", "rfh_avg", "rfq", "r1h", "r1h_avg", "r1q",
                   "r3h", "r3h_avg", "r3q", "version"]]
    log.info("rainfall: excluded %d CHIRPS-GEFS forecast rows", excluded_forecast)
    return out, defs, {"rainfall_dekadal": dek_out}


def normalize_ndvi():
    snap = _snap("wfp_ndvi_sdn")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.files()[0], low_memory=False)
    df = df[df["date"].astype(str).str.match(r"\d{4}-")].copy()
    for c in ("vim", "vim_avg", "viq"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["date"] = pd.to_datetime(df["date"])
    df = _merge_duplicate_polygons(df, ["vim", "vim_avg", "viq"], "wfp_ndvi_sdn")
    df["month"] = df.date.dt.to_period("M").dt.to_timestamp()
    g = df.groupby(["PCODE", "month"]).agg(ndvi=("vim", "mean"), ndvi_lta=("vim_avg", "mean"),
                                           n_dekads=("vim", "count")).reset_index()
    g["ndvi_pct_normal"] = 100 * g.ndvi / g.ndvi_lta
    ms = {pc: resolver.resolve(pcode=pc) for pc in g.PCODE.unique()}
    g["geographic_id"] = g.PCODE.map(lambda p: ms[p].geo_id)
    g["geographic_level"] = g.PCODE.map(lambda p: {1: "adm1", 2: "adm2"}.get(ms[p].level, "unmatched"))
    g["geo_match_method"] = g.PCODE.map(lambda p: ms[p].method)
    g["geographic_name"] = g.geographic_id.map(resolver.name)
    g["q"] = np.where(g.n_dekads == 3, 0.85, 0.7)
    frames = []
    for col, unit in (("ndvi", "NDVI (0-1)"), ("ndvi_lta", "NDVI (0-1)"), ("ndvi_pct_normal", "% of LTA")):
        sub = g[g[col].notna()]
        frames.append(pd.DataFrame({
            "indicator": col, "value": sub[col], "unit": unit, "geographic_id": sub.geographic_id,
            "geographic_name": sub.geographic_name, "geographic_level": sub.geographic_level,
            "geo_match_method": sub.geo_match_method, "observation_date": sub.month,
            "reporting_period_start": sub.month, "reporting_period_end": sub.month + pd.offsets.MonthEnd(0),
            "data_nature": C.SATELLITE_ESTIMATE if col == "ndvi" else C.DERIVED, "quality_score": sub.q,
            "missingness_status": np.where(sub.n_dekads == 3, "observed", "partial_period"),
            "attributes": sub.n_dekads.map(lambda n: {"n_dekads": int(n)})}))
    obs = pd.concat(frames, ignore_index=True)
    out = C.build_observations(obs, "wfp_ndvi_sdn", snap)
    defs = [ind("ndvi", "NDVI, monthly mean (MODIS)", "NDVI (0-1)", "environment",
                "Mean of available dekadal NDVI composites in the month.", False, C.SATELLITE_ESTIMATE),
            ind("ndvi_lta", "NDVI long-term average", "NDVI (0-1)", "environment", "LTA 2002-2018.", None,
                C.DERIVED),
            ind("ndvi_pct_normal", "NDVI, % of normal", "% of LTA", "environment",
                "100 × monthly NDVI / LTA. Not a direct food-security measure.", False, C.DERIVED)]
    return out, defs, {}


# ---------------------------------------------------------------- Displacement
DTM_PRIMARY_ORDER = ["Armed Clashes in Sudan (Overview)", "Armed Clashes in Sudan", "Darfur conflict"]


def normalize_dtm():
    snap = _snap("iom_dtm_sdn")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.files()[0], low_memory=False)
    df = df[pd.to_numeric(df["adminLevel"], errors="coerce").notna()].copy()
    df["adminLevel"] = df.adminLevel.astype(int)
    df["numPresentIdpInd"] = pd.to_numeric(df.numPresentIdpInd, errors="coerce")
    df["date"] = pd.to_datetime(df.reportingDate, errors="coerce")
    ms = []
    for lvl, p1, n1, p2, n2 in zip(df.adminLevel, df.admin1Pcode, df.admin1Name, df.admin2Pcode, df.admin2Name):
        if lvl == 0:
            ms.append(C.GeoMatch("SD", 0, "pcode", None, 1))
        elif lvl == 1:
            ms.append(resolver.resolve(n1, None, p1))
        else:
            ms.append(resolver.resolve(n1, n2, p2))
    df["geographic_id"] = [m.geo_id for m in ms]
    df["geo_match_method"] = [m.method for m in ms]
    df["geographic_level"] = [{0: "adm0", 1: "adm1", 2: "adm2"}[l] if m.geo_id else "unmatched"
                              for l, m in zip(df.adminLevel, ms)]
    df["geographic_name"] = np.select([df.adminLevel == 0, df.adminLevel == 1],
                                      [df.admin0Name, df.admin1Name], df.admin2Name)
    obs = pd.DataFrame({
        "indicator": "idp_population", "value": df.numPresentIdpInd, "unit": "persons",
        "geographic_id": df.geographic_id, "geographic_name": df.geographic_name,
        "geographic_level": df.geographic_level, "geo_match_method": df.geo_match_method,
        "observation_date": df.date, "data_nature": C.ESTIMATE,
        "quality_score": 0.7 + np.array([C.quality_from_match(m) for m in df.geo_match_method]),
        "attributes": [{"operation": o, "round": r, "reason": rs, "origin_adm1": oa, "origin_adm1_pcode": op,
                        "assessment_type": a} for o, r, rs, oa, op, a in
                       zip(df.operation, df.roundNumber, df.displacementReason, df.idpOriginAdmin1Name,
                           df.idpOriginAdmin1Pcode, df.assessmentType)]})
    out = C.build_observations(obs, "iom_dtm_sdn", snap)
    # Processed series: per unit/date/operation, summed over partitioning dims (reason, origin)
    ser = (df.groupby(["geographic_id", "geographic_level", "adminLevel", "operation", "roundNumber", "date"],
                      dropna=False).numPresentIdpInd.sum(min_count=1).reset_index()
           .rename(columns={"numPresentIdpInd": "idps"}))
    ser["operation_rank"] = ser.operation.map({o: i for i, o in enumerate(DTM_PRIMARY_ORDER)}).fillna(99)
    defs = [ind("idp_population", "Internally displaced persons present (IOM DTM)", "persons", "displacement",
                "Key-informant estimate of IDPs present. Series from different DTM operations measure "
                "different populations and must not be summed.", True, C.ESTIMATE)]
    return out, defs, {"idp_series": ser}


def _hapi_geo(df, resolver):
    ms = []
    for lvl, c1, c2 in zip(df.admin_level, df.get("admin1_code", [None] * len(df)),
                           df.get("admin2_code", [None] * len(df))):
        if lvl == 0:
            ms.append(C.GeoMatch("SD", 0, "pcode", None, 1))
        elif lvl == 1:
            ms.append(resolver.resolve(pcode=c1))
        else:
            ms.append(resolver.resolve(pcode=c2))
    names = np.select([df.admin_level == 0, df.admin_level == 1],
                      ["Sudan", df.get("admin1_name", "")], df.get("admin2_name", ""))
    return ms, names


def drop_unfinished_periods(df: pd.DataFrame, retrieved_at, dataset_id: str) -> pd.DataFrame:
    """Drop rows whose reference period had not ended when the file was retrieved.

    A month downloaded mid-way holds only the events recorded so far; kept as a full month it would read
    as a sharp fall and pull down every rolling window that includes it.
    """
    if not retrieved_at or "reference_period_end" not in df:
        return df
    cutoff = pd.Timestamp(retrieved_at)
    cutoff = (cutoff.tz_convert("UTC") if cutoff.tzinfo else cutoff).tz_localize(None).normalize()
    end = pd.to_datetime(df.reference_period_end, errors="coerce", utc=True).dt.tz_localize(None)
    unfinished = end.notna() & (end.dt.normalize() >= cutoff)
    if unfinished.any():
        periods = sorted(pd.to_datetime(df.loc[unfinished, "reference_period_start"], errors="coerce",
                                        utc=True).dt.strftime("%Y-%m").dropna().unique())
        C.record_quality(dataset_id, "unfinished_period_excluded", "info",
                         f"Period(s) {', '.join(periods)} had not ended at retrieval ({cutoff.date()}); "
                         "their partial counts were excluded.", int(unfinished.sum()))
    return df[~unfinished]


def normalize_hapi_conflict():
    snap = _snap("hapi_conflict_events")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.files()[0], low_memory=False)
    df = df[pd.to_numeric(df.admin_level, errors="coerce").notna()].copy()
    df["admin_level"] = df.admin_level.astype(int)
    ms, names = _hapi_geo(df, resolver)
    df = _geo_cols(df, ms, names)
    outside = df.geographic_id.isna()
    if outside.any():
        C.record_quality("hapi_conflict_events", "outside_current_boundaries", "warning",
                         "Rows without a current Sudan p-code (provider admin names in present-day South Sudan, "
                         "pre-2011) were excluded. Examples: "
                         + ", ".join(sorted(df[outside].provider_admin1_name.dropna().astype(str).unique())[:8]),
                         int(outside.sum()))
    df = df[~outside]
    df = drop_unfinished_periods(df, snap.manifest.get("retrieved_at"), "hapi_conflict_events")
    for c in ("events", "fatalities"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    n0 = len(df)
    df = (df.groupby(["geographic_id", "geographic_name", "geographic_level", "geo_match_method", "event_type",
                      "reference_period_start", "reference_period_end"], dropna=False)
          [["events", "fatalities"]].sum(min_count=1).reset_index())
    if n0 > len(df):
        C.record_quality("hapi_conflict_events", "multi_provider_rows_summed", "info",
                         "Several provider admin names map to the same p-code; their counts were summed.",
                         n0 - len(df))
    frames = []
    for col in ("events", "fatalities"):
        frames.append(pd.DataFrame({
            "indicator": "conflict_" + col + "_" + df.event_type.astype(str),
            "value": pd.to_numeric(df[col], errors="coerce"), "unit": "count",
            "geographic_id": df.geographic_id, "geographic_name": df.geographic_name,
            "geographic_level": df.geographic_level, "geo_match_method": df.geo_match_method,
            "observation_date": df.reference_period_start, "reporting_period_start": df.reference_period_start,
            "reporting_period_end": df.reference_period_end, "data_nature": C.OBSERVED,
            "quality_score": 0.75, "attributes": None}))
    out = C.build_observations(pd.concat(frames, ignore_index=True), "hapi_conflict_events", snap)
    defs = []
    for et in df.event_type.dropna().unique():
        note = " Includes civilian-targeting events (do not add)." if et == "political_violence" else ""
        defs += [ind(f"conflict_events_{et}", f"ACLED {et.replace('_', ' ')} events", "count", "conflict",
                     "Monthly event count aggregated to admin unit." + note, True),
                 ind(f"conflict_fatalities_{et}", f"ACLED {et.replace('_', ' ')} fatalities", "count",
                     "conflict", "Reported fatalities (conservative)." + note, True)]
    return out, defs, {}


def normalize_sudan_shahid():
    """Sudan Shahid documented incidents (connector output: counts per month × locality × source) → monthly
    counts per locality, state and country, with the split by source in ``attributes``."""
    did = "sudan_shahid_verified"
    snap = _snap(did)
    resolver = C.GeoResolver()
    df = pd.DataFrame(json.loads(snap.files()[0].read_text(encoding="utf-8")))
    retrieved = pd.Timestamp(snap.manifest["retrieved_at"]).strftime("%Y-%m")
    unfinished = df.month >= retrieved
    if unfinished.any():
        C.record_quality(did, "unfinished_period_excluded", "info",
                         f"Month(s) {', '.join(sorted(df[unfinished].month.unique()))} had not ended at retrieval; "
                         "their incidents were excluded.", int(df[unfinished].incidents.sum()))
    df = df[~unfinished].copy()
    df["adm2_id"] = [p if isinstance(p, str) and p in resolver.valid else None for p in df.adm2_pcode]
    # incidents placed outside every locality polygon fall back to the provider's state name
    state_name = [re.sub(r"\s*\(.*\)\s*$", "", p) if isinstance(p, str) else None for p in df.province]
    df["adm1_id"] = [resolver.units.loc[a2, "adm1_id"] if isinstance(a2, str) else resolver.adm1(s).geo_id
                     for a2, s in zip(df.adm2_id, state_name)]
    lost = df.adm1_id.isna()
    if lost.any():
        C.record_quality(did, "incident_not_located", "warning",
                         "Incidents outside the locality polygons whose state name did not match a COD state; "
                         "counted only in the national total.", int(df[lost].incidents.sum()))
    if df.adm2_id.isna().any():
        C.record_quality(did, "incident_state_only", "info",
                         "Incidents outside the locality polygons (or without coordinates), placed by state name: "
                         "counted at state and national level only.", int(df[df.adm2_id.isna()].incidents.sum()))
    df["adm0_id"] = "SD"
    frames = []
    for lvl, col in (("adm2", "adm2_id"), ("adm1", "adm1_id"), ("adm0", "adm0_id")):
        g = df[df[col].notna()].groupby([col, "month", "source"]).incidents.sum().unstack("source", fill_value=0)
        total = g.sum(axis=1)
        start = pd.to_datetime(g.index.get_level_values("month") + "-01")
        frames.append(pd.DataFrame({
            "indicator": "verified_incidents", "value": total.values.astype(float), "unit": "count",
            "geographic_id": g.index.get_level_values(col),
            "geographic_name": [resolver.name(x) or "Sudan" for x in g.index.get_level_values(col)],
            "geographic_level": lvl, "geo_match_method": "point_in_polygon" if lvl == "adm2" else "pcode",
            "observation_date": start, "reporting_period_start": start,
            "reporting_period_end": start + pd.offsets.MonthEnd(0), "data_nature": C.OBSERVED,
            "quality_score": 0.6,
            "attributes": [{"by_source": {k: int(v) for k, v in r.items() if v}} for _, r in g.iterrows()]}))
    out = C.build_observations(pd.concat(frames, ignore_index=True), did, snap)
    defs = [ind("verified_incidents", "Documented incidents, verified media (Sudan Shahid: CIR, partners, satellite)",
                "count", "conflict",
                "Monthly count of incidents documented by photos, videos or satellite images that CIR or a C4ADS "
                "partner located and checked. It follows how much footage is found and verified, not how much "
                "violence there is: no incidents in a month does not mean no violence. ACLED rows excluded.",
                True)]
    return out, defs, {}


HNO_STATUS = {"INN":"in_need", "TGT": "targeted", "AFF": "affected", "REA": "reached", "all": "population"}


def normalize_hapi_hno():
    snap = _snap("hapi_humanitarian_needs")
    resolver = C.GeoResolver()
    df = pd.read_csv(snap.files()[0], low_memory=False)
    df = df[pd.to_numeric(df.admin_level, errors="coerce").notna()].copy()
    df["admin_level"] = df.admin_level.astype(int)
    df = df[df.category.isna() | (df.category.astype(str).str.lower() == "total")]
    key = ["admin_level", "admin1_code", "admin2_code", "sector_name", "population_status", "reference_period_start"]
    n0 = len(df)
    df = df.sort_values("category", na_position="first").drop_duplicates(key, keep="first")
    C.record_quality("hapi_humanitarian_needs", "total_category_duplicates", "info",
                     "HAPI publishes totals both with category=NULL and category='total' (identical values); "
                     "one copy kept.", n0 - len(df))
    ms, names = _hapi_geo(df, resolver)
    df = _geo_cols(df, ms, names)
    df["indicator"] = "hno_" + df.population_status.map(HNO_STATUS).fillna("other") + "_" + df.sector_name.map(slug)
    obs = pd.DataFrame({
        "indicator": df.indicator, "value": pd.to_numeric(df.population, errors="coerce"), "unit": "persons",
        "geographic_id": df.geographic_id, "geographic_name": df.geographic_name,
        "geographic_level": df.geographic_level, "geo_match_method": df.geo_match_method,
        "observation_date": df.reference_period_start, "reporting_period_start": df.reference_period_start,
        "reporting_period_end": df.reference_period_end, "data_nature": C.PLANNING_FIGURE, "quality_score": 0.7,
        "attributes": [{"sector": s, "population_status": p} for s, p in zip(df.sector_name, df.population_status)]})
    out = C.build_observations(obs, "hapi_humanitarian_needs", snap)
    defs = [ind(i, f"HNO {HNO_STATUS.get(p, p)} – {s}", "persons", "humanitarian",
                "OCHA Humanitarian Needs Overview planning figure (not a measurement).",
                True if p in ("INN", "AFF") else None, C.PLANNING_FIGURE)
            for i, p, s in df[["indicator", "population_status", "sector_name"]].drop_duplicates().values]
    return out, defs, {}


def normalize_hapi_small():
    """INFORM national risk + OPHI poverty (+ HAPI IDPs registered as cross-check only)."""
    outs, defs = [], []
    snap = raw.latest_snapshot("hapi_national_risk")
    if snap:
        df = pd.read_csv(snap.files()[0])
        rows = []
        for col, label in (("overall_risk", "INFORM overall risk"), ("hazard_exposure_risk", "INFORM hazard & exposure"),
                           ("vulnerability_risk", "INFORM vulnerability"),
                           ("coping_capacity_risk", "INFORM lack of coping capacity"), ("risk_class", "INFORM risk class")):
            for r in df.itertuples():
                rows.append({"indicator": f"inform_{col}", "value": getattr(r, col), "unit": "index (0-10)"
                             if col != "risk_class" else "class (1-5)", "geographic_id": "SD",
                             "geographic_name": "Sudan", "geographic_level": "adm0",
                             "observation_date": r.reference_period_start,
                             "reporting_period_start": r.reference_period_start,
                             "reporting_period_end": r.reference_period_end, "data_nature": C.DERIVED,
                             "quality_score": 0.8})
            defs.append(ind(f"inform_{col}", label, "index", "humanitarian", "INFORM Risk Index.", True, C.DERIVED))
        outs.append(("hapi_national_risk", C.build_observations(pd.DataFrame(rows), "hapi_national_risk", snap)))
    snap = raw.latest_snapshot("hapi_poverty")
    if snap:
        resolver = C.GeoResolver()
        df = pd.read_csv(snap.files()[0])
        df = df[pd.to_numeric(df.admin_level, errors="coerce").notna()].copy()
        df["admin_level"] = df.admin_level.astype(int)
        ms = [C.GeoMatch("SD", 0, "pcode") if l == 0 else
              resolver.resolve(an, None, c) for l, c, an in zip(df.admin_level, df.admin1_code, df.admin1_name)]
        names = np.where(df.admin_level == 0, "Sudan", df.admin1_name)
        df = _geo_cols(df, ms, names)
        rows = []
        for col, unit in (("mpi", "index (0-1)"), ("headcount_ratio", "%"), ("intensity_of_deprivation", "%"),
                          ("vulnerable_to_poverty", "%"), ("in_severe_poverty", "%")):
            rows.append(pd.DataFrame({"indicator": f"mpi_{col}" if col != "mpi" else "mpi",
                                      "value": pd.to_numeric(df[col], errors="coerce"), "unit": unit,
                                      "geographic_id": df.geographic_id, "geographic_name": df.geographic_name,
                                      "geographic_level": df.geographic_level,
                                      "geo_match_method": df.geo_match_method,
                                      "observation_date": df.reference_period_start,
                                      "reporting_period_start": df.reference_period_start,
                                      "reporting_period_end": df.reference_period_end, "data_nature": C.ESTIMATE,
                                      "quality_score": 0.75}))
            defs.append(ind(f"mpi_{col}" if col != "mpi" else "mpi", f"Multidimensional poverty – {col.replace('_', ' ')}",
                            unit, "socioeconomic", "OPHI Global MPI (survey-based, pre-2023).", True, C.ESTIMATE))
        outs.append(("hapi_poverty", C.build_observations(pd.concat(rows), "hapi_poverty", snap)))
    snap = raw.latest_snapshot("hapi_refugees")
    if snap:
        df = pd.read_csv(snap.files()[0], low_memory=False)
        df["population"] = pd.to_numeric(df.population, errors="coerce")
        rows = []
        for role, mask, lab in (("hosted_in_sudan", df.asylum_location_code == "SDN", "hosted in Sudan"),
                                ("from_sudan_abroad", df.origin_location_code == "SDN", "originating from Sudan, abroad")):
            sub = df[mask]
            tot = sub[(sub.gender == "all") & (sub.age_range == "all")]
            if tot.empty:
                tot = sub
            agg = tot.groupby(["population_group", "reference_period_start", "reference_period_end"]
                              ).population.sum(min_count=1).reset_index()
            for r in agg.itertuples():
                rows.append({"indicator": f"unhcr_{role}_{r.population_group.lower()}", "value": r.population,
                             "unit": "persons", "geographic_id": "SD", "geographic_name": "Sudan",
                             "geographic_level": "adm0", "observation_date": r.reference_period_start,
                             "reporting_period_start": r.reference_period_start,
                             "reporting_period_end": r.reference_period_end, "data_nature": C.OBSERVED,
                             "quality_score": 0.85})
            for g in agg.population_group.unique():
                defs.append(ind(f"unhcr_{role}_{g.lower()}", f"UNHCR {g} {lab}", "persons", "displacement",
                                "UNHCR population statistics (REF refugees, ASY asylum-seekers, OOC others of "
                                "concern, IDP, RET returnees, STA stateless, OIP other in need).", None))
        outs.append(("hapi_refugees", C.build_observations(pd.DataFrame(rows), "hapi_refugees", snap)))
    return outs, defs


# ------------------------------------------------------------------- FAOSTAT
FAO_FLAG_Q = {"A": 0.9, "X": 0.8, "E": 0.7, "I": 0.6, "T": 0.75, "P": 0.75, "B": 0.75, "M": 0.0}


def _fao_rows(df, value_col="Value", flag_col="Flag"):
    former = df["Area Code"].astype(int) == 206
    return pd.DataFrame({
        "indicator": "fao_" + df.Element.map(slug) + "__" + df.Item.map(slug),
        "value": pd.to_numeric(df[value_col], errors="coerce"), "unit": df.Unit,
        "geographic_id": np.where(former, None, "SD"),
        "geographic_name": np.where(former, "Sudan (former, incl. South Sudan)", "Sudan"),
        "geographic_level": np.where(former, "adm0_former", "adm0"), "geo_match_method": "fao_area_code",
        "observation_date": pd.to_datetime(df.Year.astype(int).astype(str) + "-01-01"),
        "reporting_period_start": pd.to_datetime(df.Year.astype(int).astype(str) + "-01-01"),
        "reporting_period_end": pd.to_datetime(df.Year.astype(int).astype(str) + "-12-31"),
        "data_nature": C.OBSERVED, "quality_score": df[flag_col].fillna("A").map(FAO_FLAG_Q).fillna(0.7),
        "attributes": [{"area_code": int(a), "item_code": int(i), "element_code": int(e), "flag": f}
                       for a, i, e, f in zip(df["Area Code"], df["Item Code"], df["Element Code"], df[flag_col])]})


def normalize_faostat():
    outs, defs = [], []
    snap = raw.latest_snapshot("faostat_qcl_sdn")
    frames = []
    if snap:
        df = pd.read_csv(snap.files()[0], low_memory=False)
        df = df[pd.to_numeric(df["Area Code"], errors="coerce").notna()]
        df = df[pd.to_numeric(df["Year"], errors="coerce").notna()]
        outs.append(("faostat_qcl_sdn", C.build_observations(_fao_rows(df), "faostat_qcl_sdn", snap)))
        frames.append(df[["Item", "Element", "Unit"]])
    snap = raw.latest_snapshot("faostat_bulk_qcl")
    if snap:
        z = zipfile.ZipFile(snap.files()[0])
        name = [n for n in z.namelist() if n.endswith("_Africa.csv")][0]
        w = pd.read_csv(z.open(name), encoding="latin-1", low_memory=False)
        w = w[w["Area Code"].isin([276])]
        ycols = [c for c in w.columns if re.fullmatch(r"Y\d{4}", c)]
        long = w.melt(id_vars=["Area Code", "Area", "Item Code", "Item", "Element Code", "Element", "Unit"],
                      value_vars=ycols, var_name="Y", value_name="Value")
        flags = w.melt(id_vars=["Area Code", "Item Code", "Element Code"],
                       value_vars=[c + "F" for c in ycols], var_name="YF", value_name="Flag")
        flags["Y"] = flags.YF.str[:-1]
        long = long.merge(flags.drop(columns="YF"), on=["Area Code", "Item Code", "Element Code", "Y"], how="left")
        long["Year"] = long.Y.str[1:].astype(int)
        long = long[long.Value.notna()]
        outs.append(("faostat_bulk_qcl", C.build_observations(_fao_rows(long), "faostat_bulk_qcl", snap)))
        frames.append(long[["Item", "Element", "Unit"]])
    if frames:
        for item, el, unit in pd.concat(frames).drop_duplicates(["Item", "Element"]).values:
            defs.append(ind(f"fao_{slug(el)}__{slug(item)}", f"{item} – {el}", unit, "agriculture",
                            "FAOSTAT QCL. 'Sudan (former)' (≤2011) includes South Sudan and is stored as a "
                            "separate geography.", None))
    snap = raw.latest_snapshot("faostat_fs_sdn")
    if snap:
        df = pd.read_csv(snap.files()[0], low_memory=False)
        df = df[pd.to_numeric(df["Area Code"], errors="coerce").notna()]
        raw_v = df.Value.astype("string").fillna("")
        val = pd.to_numeric(raw_v.str.replace("<", "", regex=False), errors="coerce")
        obs = pd.DataFrame({
            "indicator": "fao_fs_" + df["Item Code"].astype(str) + df.Element.map(
                {"Value": "", "Confidence interval: Lower bound": "_ci_lower",
                 "Confidence interval: Upper bound": "_ci_upper"}).fillna("_" + df.Element.map(slug)),
            "value": val, "unit": df.Unit,
            "original_value": raw_v, "geographic_id": "SD", "geographic_name": "Sudan", "geographic_level": "adm0",
            "geo_match_method": "fao_area_code", "observation_date": df.StartDate,
            "reporting_period_start": df.StartDate, "reporting_period_end": df.EndDate, "data_nature": C.ESTIMATE,
            "quality_score": df.Flag.map(FAO_FLAG_Q).fillna(0.7),
            "attributes": [{"item": i, "flag": f, "censored": "<" in str(v)} for i, f, v in zip(df.Item, df.Flag, raw_v)]})
        outs.append(("faostat_fs_sdn", C.build_observations(obs, "faostat_fs_sdn", snap)))
        for code, item, unit, el in df[["Item Code", "Item", "Unit", "Element"]].drop_duplicates(
                ["Item Code", "Element"]).values:
            sfx = {"Value": "", "Confidence interval: Lower bound": "_ci_lower",
                   "Confidence interval: Upper bound": "_ci_upper"}.get(el, "_" + slug(el))
            defs.append(ind(f"fao_fs_{code}{sfx}", item + ("" if not sfx else f" ({el})"), unit, "food_security", "FAOSTAT Suite of Food Security "
                            "Indicators (national; often 3-year averages). '<x' values stored as x, flagged "
                            "censored.", None, C.ESTIMATE))
    return outs, defs


def normalize_wdi():
    from thara.registry.sources import DATASET_INDEX
    snap = _snap("wb_wdi_sdn")
    labels = DATASET_INDEX["wb_wdi_sdn"].params["indicators"]
    rows = []
    for f in snap.manifest["files"]:
        js = json.loads((snap.path / f["filename"]).read_text(encoding="utf-8"))
        if len(js) < 2 or not js[1]:
            continue
        for e in js[1]:
            y = e["date"]
            rows.append({"indicator": "wdi_" + slug(e["indicator"]["id"]), "value": e["value"],
                         "unit": labels.get(e["indicator"]["id"], ""), "geographic_id": "SD", "geographic_name": "Sudan",
                         "geographic_level": "adm0", "observation_date": f"{y}-01-01",
                         "reporting_period_start": f"{y}-01-01", "reporting_period_end": f"{y}-12-31",
                         "data_nature": C.OBSERVED, "quality_score": 0.8,
                         "attributes": {"wdi_code": e["indicator"]["id"], "obs_status": e.get("obs_status")}})
    obs = pd.DataFrame(rows)
    # WDI returns null for unavailable years: drop those (absence ≠ zero) rather than storing empty rows
    obs = obs[obs.value.notna()]
    out = C.build_observations(obs, "wb_wdi_sdn", snap)
    defs = [ind("wdi_" + slug(k), v, v[v.rfind("(") + 1:-1] if "(" in v else "", "socioeconomic",
                f"World Bank WDI {k}.", None) for k, v in labels.items()]
    return out, defs, {}


def normalize_cod_ps():
    snap = _snap("cod_ps_sdn")
    resolver = C.GeoResolver()
    rows = []
    for f in snap.manifest["files"]:
        m = re.search(r"adm(\d)_(\d{4})", f["filename"])
        if not m:
            continue
        lvl, yr = int(m.group(1)), int(m.group(2))
        df = pd.read_csv(snap.path / f["filename"])
        for r in df.itertuples():
            pc = getattr(r, f"ADM{lvl}_PCODE")
            gm = resolver.resolve(pcode=pc)
            rows.append({"indicator": "population_total", "value": float(r.T_TL), "unit": "persons",
                         "geographic_id": gm.geo_id, "geographic_name": getattr(r, f"ADM{lvl}_EN"),
                         "geographic_level": f"adm{lvl}", "geo_match_method": gm.method,
                         "observation_date": f"{yr}-07-01", "reporting_period_start": f"{yr}-01-01",
                         "reporting_period_end": f"{yr}-12-31", "data_nature": C.ESTIMATE, "quality_score": 0.7,
                         "attributes": {"projection_year": yr, "base": "2008 census projection"}})
    out = C.build_observations(pd.DataFrame(rows), "cod_ps_sdn", snap)
    return out, [ind("population_total", "Total population (COD-PS)", "persons", "population",
                     "CBS/UNFPA projection; does not reflect post-2023 displacement.", None, C.ESTIMATE)], {}


NORMALIZERS = {
    "cod_ps_sdn": normalize_cod_ps,
    "ipc_sdn": normalize_ipc,
    "fewsnet_ipc_sdn": normalize_fewsnet,
    "wfp_food_prices_sdn": normalize_wfp_prices,
    "wfp_rainfall_sdn": normalize_rainfall,
    "wfp_ndvi_sdn": normalize_ndvi,
    "iom_dtm_sdn": normalize_dtm,
    "hapi_conflict_events": normalize_hapi_conflict,
    "sudan_shahid_verified": normalize_sudan_shahid,
    "hapi_humanitarian_needs": normalize_hapi_hno,
    "wb_wdi_sdn": normalize_wdi,
}
MULTI_NORMALIZERS = {"hapi_small": normalize_hapi_small, "faostat": normalize_faostat}


def upsert_indicators(defs: list[dict]) -> None:
    if not defs:
        return
    d = pd.DataFrame(defs).drop_duplicates("indicator", keep="last")
    with db.session() as con:
        con.execute("DELETE FROM indicators WHERE indicator IN (SELECT UNNEST(?))", [d.indicator.tolist()])
        con.register("_ind", d)
        con.execute("INSERT INTO indicators (indicator,label,unit,description,domain,higher_is_worse,data_nature) "
                    "SELECT indicator,label,unit,description,domain,higher_is_worse,data_nature FROM _ind")


def all_normalizers() -> dict:
    from thara.normalize.agri_nutrition import NORMALIZERS as AGRI_NUTRITION  # imports helpers from this module
    from thara.normalize.health_access import NORMALIZERS as HEALTH_ACCESS
    return {**NORMALIZERS, **AGRI_NUTRITION, **HEALTH_ACCESS}


def run_normalization(only: list[str] | None = None) -> list[dict]:
    results = []
    for did, fn in all_normalizers().items():
        if only and did not in only:
            continue
        if raw.latest_snapshot(did) is None:
            results.append({"dataset_id": did, "status": "no_snapshot"})
            continue
        try:
            obs, defs, extra = fn()
            upsert_indicators(defs)
            results.append({**C.persist(did, obs, extra), "status": "ok"})
        except Exception as e:
            log.exception("normalisation failed: %s", did)
            results.append({"dataset_id": did, "status": "error", "error": f"{type(e).__name__}: {e}"})
    for key, fn in MULTI_NORMALIZERS.items():
        if only and key not in only:
            continue
        try:
            outs, defs = fn()
            upsert_indicators(defs)
            for did, obs in outs:
                results.append({**C.persist(did, obs), "status": "ok"})
        except Exception as e:
            log.exception("normalisation failed: %s", key)
            results.append({"dataset_id": key, "status": "error", "error": f"{type(e).__name__}: {e}"})
    return results
