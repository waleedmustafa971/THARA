"""Version-controlled feature definitions.

Every feature used by any model is declared here. Changing a definition requires
bumping FEATURE_VERSION; model runs record the feature version they used.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

FEATURE_VERSION = "1.2.0"  # 1.1.0: cropland (JRC ASAP) and state crop-production features;
#                             1.2.0: health access, humanitarian presence, WorldPop baseline


@dataclass(frozen=True)
class Feature:
    name: str
    definition: str
    method: str
    unit: str
    source: str
    geographic_level: str
    temporal_aggregation: str
    missing_treatment: str
    lag_note: str = "Computed only from data dated on or before the issue month (no leakage)."


FEATURES: list[Feature] = [
    Feature("rain_1m_pct", "Rainfall in the month as % of long-term average", "WFP r1q at last dekad of month",
            "% of LTA", "wfp_rainfall_sdn (CHIRPS)", "adm2", "monthly", "Left missing; no imputation."),
    Feature("rain_3m_pct", "3-month rainfall as % of LTA", "WFP r3q at last dekad of month", "% of LTA",
            "wfp_rainfall_sdn (CHIRPS)", "adm2", "3-month rolling", "Left missing."),
    Feature("rain_season_pct", "Main-season (Jun–Oct) cumulative rainfall as % of LTA for the most recent "
            "completed or ongoing season", "100 × Σ rainfall_1m / Σ rainfall_1m_lta over Jun–Oct months ≤ issue month",
            "% of LTA", "wfp_rainfall_sdn", "adm2", "seasonal", "Missing if <3 season months observed."),
    Feature("rain_6m_pct", "6-month rainfall as % of LTA", "100 × Σ6 rainfall_1m / Σ6 rainfall_1m_lta",
            "% of LTA", "wfp_rainfall_sdn", "adm2", "6-month rolling", "Missing if <6 months observed."),
    Feature("drought_persistence", "Consecutive main-season months with 1-month rainfall < 80% of LTA",
            "Run length counted back from the latest season month (dry-season months skipped)", "months",
            "wfp_rainfall_sdn", "adm2", "seasonal", "0 when rainfall observed and not deficient; missing if "
            "no season rainfall observed."),
    Feature("ndvi_pct", "Monthly NDVI as % of LTA", "100 × mean(NDVI)/mean(NDVI LTA)", "% of LTA",
            "wfp_ndvi_sdn (MODIS)", "adm2", "monthly", "Left missing."),
    Feature("ndvi_season_pct", "Main-season (Jul–Oct) mean NDVI as % of LTA", "mean of ndvi_pct over Jul–Oct",
            "% of LTA", "wfp_ndvi_sdn", "adm2", "seasonal", "Missing if <2 season months observed."),
    Feature("fpar_crop_z", "Vegetation anomaly over cropland only (FPAR z-score)",
            "Monthly mean of JRC ASAP dekadal FPAR z-scores over the ASAP crop mask, cropland-weighted across ASAP "
            "units overlapping the locality", "z-score", "asap_cropland_sdn (JRC ASAP, MODIS/VIIRS)", "adm2",
            "monthly", "Left missing; missing for localities with no cropland in the mask."),
    Feature("fpar_crop_season_z", "Main-season (Jul–Oct) mean cropland FPAR z-score",
            "mean of fpar_crop_z over Jul–Oct of the season, carried ≤ 8 months", "z-score", "asap_cropland_sdn",
            "adm2", "seasonal", "Missing if <2 season months observed."),
    Feature("fparc_crop_season_z", "Season-cumulative cropland FPAR z-score (ASAP's crop-performance measure)",
            "ASAP zFPARc at the last dekad of the month over active cropland; latest in-season value carried ≤ 8 "
            "months", "z-score", "asap_cropland_sdn", "adm2", "seasonal", "Missing outside a season unless carried."),
    Feature("fpar_range_z", "Vegetation anomaly over rangeland (FPAR z-score)", "As fpar_crop_z over the ASAP "
            "rangeland mask", "z-score", "asap_cropland_sdn", "adm2", "monthly", "Left missing."),
    Feature("spi3_crop", "3-month Standardised Precipitation Index over cropland", "ASAP SPI-3 at the last dekad "
            "of the month", "SPI", "asap_cropland_sdn (CHIRPS/ECMWF)", "adm2", "3-month", "Left missing."),
    Feature("cropland_share", "Share of the locality covered by cropland", "ASAP v04 crop mask, unit statistics "
            "spread by area", "share (0-1)", "asap_cropland_sdn", "adm2", "static", "Missing if no ASAP unit overlaps."),
    Feature("cereal_prod_anom", "State sorghum + millet production vs the previous five years",
            "log(production_Y / mean production Y−5…Y−1), crops counted only if reported in Y and ≥3 baseline years",
            "log ratio", "fewsnet_crop_production_sdn (Ministry of Agriculture / FAO CFSAM)", "adm1 → adm2",
            "annual", "Missing before a state has 3 baseline years on current boundaries (from 2016).",
            lag_note="Available from April after the harvest year (publication lag) and for at most 18 months."),
    Feature("conflict_events_3m", "Political-violence events in the 3 months up to issue month",
            "Σ ACLED political_violence events", "count", "hapi_conflict_events (ACLED)", "adm2", "3-month sum",
            "Months without a row are treated as 0 events ONLY within ACLED's coverage period for Sudan "
            "(1997→latest month published); outside coverage → missing."),
    Feature("conflict_events_6m", "Political-violence events in the 6 months up to issue month",
            "Σ ACLED political_violence events", "count", "hapi_conflict_events (ACLED)", "adm2", "6-month sum",
            "As conflict_events_3m."),
    Feature("conflict_fatalities_6m", "Political-violence fatalities in the 6 months up to issue month",
            "Σ ACLED political_violence fatalities", "count", "hapi_conflict_events", "adm2", "6-month sum",
            "As conflict_events_3m."),
    Feature("conflict_rate_6m", "Political-violence events per 100,000 population (6 months)",
            "conflict_events_6m / population × 1e5", "events per 100k", "ACLED + COD-PS", "adm2", "6-month",
            "Missing if population missing."),
    Feature("civilian_targeting_6m", "Civilian-targeting events in 6 months", "Σ ACLED civilian_targeting",
            "count", "hapi_conflict_events", "adm2", "6-month sum", "As conflict_events_3m."),
    Feature("idp_share", "IDPs present as share of baseline population",
            "Latest DTM value (primary operation series) ≤ issue month / COD-PS population", "ratio",
            "iom_dtm_sdn + cod_ps_sdn", "adm2", "point-in-time (last observation carried ≤ 6 months)",
            "Missing if no DTM observation in previous 6 months; staleness recorded in idp_age_months."),
    Feature("idp_age_months", "Months since the DTM observation used for idp_share", "issue month − DTM date",
            "months", "iom_dtm_sdn", "adm2", "point-in-time", "Missing with idp_share."),
    Feature("idp_growth_6m", "Log change in IDPs present over 6 months", "log1p(idps_t) − log1p(idps_t-6)",
            "log ratio", "iom_dtm_sdn", "adm2", "6-month", "Missing unless both endpoints observed (±2 months)."),
    Feature("sorghum_price_yoy", "Year-on-year log change of retail sorghum price (state median of markets)",
            "log(p_t) − log(p_t-12) on state median SDG/kg", "log ratio", "wfp_food_prices_sdn", "adm1 → adm2",
            "monthly", "Missing if either month unobserved in the state (no cross-state borrowing).",
            ),
    Feature("sorghum_price_3m", "3-month log change of retail sorghum price (state median)",
            "log(p_t) − log(p_t-3)", "log ratio", "wfp_food_prices_sdn", "adm1 → adm2", "monthly", "As above."),
    Feature("sorghum_price_usd_yoy", "Year-on-year log change of retail sorghum price in USD (parallel-rate "
            "deflated proxy for real price)", "log(p_usd_t) − log(p_usd_t-12)", "log ratio", "wfp_food_prices_sdn",
            "adm1 → adm2", "monthly", "As above."),
    Feature("log_population", "Log baseline population", "log(COD-PS 2025 total)", "log persons", "cod_ps_sdn",
            "adm2", "static", "Missing for 1 locality without COD-PS figure."),
    Feature("health_attacks_6m", "Reported attacks on health care in the state, last 6 months",
            "Σ Insecurity Insight incidents over months t-5..t", "count", "insecurity_insight_sdn", "adm1 → adm2",
            "6-month sum", "0 for state-months without a report inside the database's coverage (2016-01 →), "
            "missing outside it."),
    Feature("health_attacks_change_6m", "Change in reported attacks on health care in the state",
            "log1p(health_attacks_6m_t) − log1p(health_attacks_6m_t-6)", "log ratio", "insecurity_insight_sdn",
            "adm1 → adm2", "6 vs previous 6 months", "Missing if either window is missing."),
    Feature("aid_incidents_6m", "Reported incidents affecting aid workers in the state, last 6 months",
            "Σ Insecurity Insight aid-worker incidents", "count", "insecurity_insight_sdn", "adm1 → adm2",
            "6-month sum", "As health_attacks_6m."),
    Feature("water_incidents_6m", "Reported conflict incidents affecting water systems in the state, 6 months",
            "Σ Insecurity Insight water-system incidents", "count", "insecurity_insight_sdn", "adm1 → adm2",
            "6-month sum", "As health_attacks_6m (sparse before 2025)."),
    Feature("food_system_incidents_6m", "Reported conflict incidents affecting food systems in the state, 6 months",
            "Σ Insecurity Insight food-system incidents", "count", "insecurity_insight_sdn", "adm1 → adm2",
            "6-month sum", "As health_attacks_6m."),
    Feature("partners_all", "Organisations reporting activity in the locality (any cluster)",
            "distinct organisations in OCHA's monthly 3W", "organisations", "ocha_3w_sdn", "adm2", "monthly",
            "0 when the locality appears in no report of a covered month (2024-01 →); missing before 2024."),
    Feature("partners_health", "Organisations reporting health activities in the locality", "as partners_all",
            "organisations", "ocha_3w_sdn", "adm2", "monthly", "As partners_all."),
    Feature("partners_change_6m", "Change in organisations reporting in the locality",
            "log1p(mean of last 3 months) − log1p(mean of the 6 months before)", "log ratio", "ocha_3w_sdn", "adm2",
            "3 vs previous 6 months", "Missing unless all 9 months are covered."),
    Feature("partners_health_change_6m", "Change in organisations reporting health activities",
            "as partners_change_6m on partners_health", "log ratio", "ocha_3w_sdn", "adm2",
            "3 vs previous 6 months", "As partners_change_6m."),
    Feature("hospital_access_60min_share", "Share of population within 60 min drive of a hospital (potential)",
            "HeiGIT isochrones × population", "share (0-1)", "heigit_health_access_sdn", "adm2", "static (Feb 2026)",
            "Missing for localities HeiGIT does not list."),
    Feature("phc_access_60min_share", "Share of population within 60 min drive of primary health care (potential)",
            "HeiGIT isochrones × population", "share (0-1)", "heigit_health_access_sdn", "adm2", "static (Feb 2026)",
            "As above."),
    Feature("worldpop_to_codps", "WorldPop population ÷ COD-PS population (baseline disagreement)",
            "population_worldpop / population", "ratio", "worldpop_sdn + cod_ps_sdn", "adm2", "annual",
            "Missing if either is missing."),
    Feature("lag_phase3plus_share", "IPC Phase 3+ share in the most recent CURRENT analysis whose period "
            "started before the issue month", "IPC published share", "share (0-1)", "ipc_sdn", "adm2",
            "per analysis", "Missing if locality not analysed in the previous round."),
    Feature("lag_phase4plus_share", "IPC Phase 4+ share in previous current analysis", "phase4 + phase5 shares",
            "share (0-1)", "ipc_sdn", "adm2", "per analysis", "As above."),
    Feature("lag_area_phase", "Derived (20%-rule) area phase in previous current analysis", "THARA derivation",
            "phase (1-5)", "ipc_sdn", "adm2", "per analysis", "As above."),
    Feature("months_since_lag_ipc", "Months between the previous analysis period start and the target period",
            "difference in months", "months", "ipc_sdn", "adm2", "per analysis", "—"),
    Feature("neighbor_lag_phase3plus", "Mean previous-round Phase 3+ share of adjacent localities (rook)",
            "border-length-weighted mean over neighbours with data", "share (0-1)", "ipc_sdn + geo_adjacency",
            "adm2", "per analysis", "Missing if no neighbour has data."),
    Feature("neighbor_gap_phase3plus", "Neighbours' previous Phase 3+ share minus own previous share (spatial "
            "gradient; level-free)", "neighbor_lag_phase3plus − lag_phase3plus_share", "share difference", "ipc_sdn",
            "adm2", "per analysis", "Missing if either term missing."),
    Feature("month_of_year", "Calendar month of target period start (seasonality: lean season Jun–Sep)",
            "1–12; encoded as lean_season flag in models", "month", "—", "—", "—", "—"),
    Feature("ipc_projection_phase3plus", "IPC's own projected Phase 3+ share for the target period, from the "
            "latest analysis published before the issue month (benchmark, not a model input by default)",
            "IPC published projection", "share (0-1)", "ipc_sdn", "adm2", "per analysis", "Missing if no projection "
            "covering the target period start."),
]

FEATURE_INDEX = {f.name: f for f in FEATURES}


def feature_records() -> list[dict]:
    return [asdict(f) | {"feature_version": FEATURE_VERSION} for f in FEATURES]
