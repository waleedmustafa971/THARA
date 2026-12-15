"""Data source and dataset registry.

Every dataset THARA ingests is declared here with its provenance metadata.
Metadata reflects what was verified during source discovery (see
docs/data_inventory.md). ``access`` is ``open`` when the pipeline can retrieve
the data without credentials, ``credentials`` when an optional key is needed.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Source:
    source_id: str
    provider: str
    name: str
    homepage: str
    access: str  # open | credentials | mixed
    notes: str = ""


@dataclass(frozen=True)
class DatasetSpec:
    dataset_id: str
    source_id: str
    name: str
    connector: str
    params: dict
    original_url: str
    license: str
    spatial_resolution: str
    temporal_resolution: str
    variables: list[str]
    units: str
    methodology: str
    limitations: str
    update_policy_days: int
    access: str = "open"
    sensitive: bool = False
    enabled: bool = True
    tags: list[str] = field(default_factory=list)

    def to_record(self) -> dict:
        d = asdict(self)
        d["variables"] = ", ".join(self.variables)
        d["tags"] = ", ".join(self.tags)
        d.pop("params")
        return d


SOURCES: list[Source] = [
    Source("ipc", "IPC Global Partnership", "Integrated Food Security Phase Classification",
           "https://www.ipcinfo.org/", "mixed",
           "Official IPC data published on HDX (CC0). The IPC API (api.ipcinfo.org) requires a key."),
    Source("fewsnet", "FEWS NET (USAID)", "Famine Early Warning Systems Network",
           "https://fews.net/sudan", "open", "FEWS NET Data Warehouse (fdw.fews.net) public API."),
    Source("wfp", "World Food Programme", "WFP VAM / HungerMap / DataViz",
           "https://www.wfp.org/", "open", "Food prices, rainfall & NDVI subnational aggregates via HDX."),
    Source("fao", "Food and Agriculture Organization", "FAOSTAT / GIEWS",
           "https://www.fao.org/faostat/", "open",
           "FAOSTAT REST API returned HTTP 521 during discovery; bulk files and HDX mirrors used instead."),
    Source("ocha", "UN OCHA", "Common Operational Datasets & HDX HAPI",
           "https://data.humdata.org/", "open", "COD-AB boundaries, COD-PS population, HAPI exports."),
    Source("iom", "International Organization for Migration", "Displacement Tracking Matrix",
           "https://dtm.iom.int/sudan", "open", "DTM admin 0-2 aggregates via HDX."),
    Source("acled", "ACLED", "Armed Conflict Location & Event Data",
           "https://acleddata.com/", "mixed",
           "Event-level data requires registration & license acceptance; THARA uses only the "
           "public monthly admin-aggregated counts redistributed via HDX/HAPI."),
    Source("shahid", "C4ADS, Centre for Information Resilience & Sudan Human Rights Hub", "Sudan Shahid map",
           "https://sudanshahid.org/", "open",
           "Verified photo/video, satellite and partner-network incidents since April 2023, published as one "
           "public GeoJSON file (no documented API, no stated licence). The map also shows ACLED events; THARA "
           "drops those rows."),
    Source("worldbank", "World Bank", "World Development Indicators",
           "https://data.worldbank.org/country/sudan", "open", "WDI API v2."),
    Source("chc", "Climate Hazards Center, UCSB", "CHIRPS precipitation",
           "https://www.chc.ucsb.edu/data/chirps", "open", "Raw rasters; WFP admin2 aggregates used by default."),
    Source("nasa", "NASA Earthdata", "GPM IMERG / MODIS",
           "https://www.earthdata.nasa.gov/", "credentials", "Requires Earthdata Login token."),
    Source("jrc", "European Commission Joint Research Centre", "ASAP – Anomaly hotSpots of Agricultural Production",
           "https://agricultural-production-hotspots.ec.europa.eu/", "open",
           "Crop- and rangeland-masked 10-day indicator statistics per GAUL2 unit; © European Union, reuse "
           "authorised with attribution (Commission Decision 2011/833/EU)."),
    Source("unicef", "UNICEF Sudan / Nutrition Cluster", "Child nutrition estimates and surveys",
           "https://www.unicef.org/sudan/", "open", "Locality-level malnutrition data published on HDX."),
    Source("worldpop", "WorldPop (University of Southampton)", "Gridded population estimates",
           "https://www.worldpop.org/", "open", "Constrained 1 km population counts per year (CC BY 4.0)."),
    Source("insecurity_insight", "Insecurity Insight", "Security in Numbers Database (SiND)",
           "https://insecurityinsight.org/", "open",
           "Attacks on health care, aid workers, water and food systems. Coordinates are censored by the provider; "
           "THARA uses state and month only (CC BY-SA 4.0)."),
    Source("heigit", "Heidelberg Institute for Geoinformation Technology", "Accessibility indicators",
           "https://heigit.org/", "open",
           "Population within travel-time bands of hospitals and primary health care, per locality (CC BY-SA 4.0)."),
    Source("copernicus", "Copernicus Data Space", "Sentinel / land products",
           "https://dataspace.copernicus.eu/", "credentials", "Requires account; connector not enabled."),
]

_HDX = "https://data.humdata.org/dataset/"

DATASETS: list[DatasetSpec] = [
    # ---------------- Geography ----------------
    DatasetSpec(
        "cod_ab_sdn", "ocha", "Sudan Subnational Administrative Boundaries (COD-AB)", "hdx",
        {"package": "cod-ab-sdn", "resources": [r"sdn_admin_boundaries\.geojson\.zip"]},
        _HDX + "cod-ab-sdn", "CC BY-IGO", "ADM0/ADM1 (states)/ADM2 (localities)", "static (versioned)",
        ["polygon geometry", "pcode", "name_en", "name_ar"], "n/a",
        "Endorsed by Sudan IMWG / OCHA.", "Locality boundaries change over time; older datasets "
        "may use pre-2020 locality sets.", 90, tags=["geography"]),
    DatasetSpec(
        "cod_ps_sdn", "ocha", "Sudan Subnational Population Statistics (COD-PS)", "hdx",
        {"package": "cod-ps-sdn", "resources": [r"sdn_admpop_adm[012]_2025\.csv", r"sdn_admpop_adm[012]_2024\.csv"]},
        _HDX + "cod-ps-sdn", "CC BY", "ADM0/1/2", "annual projection",
        ["total population", "population by sex/age"], "persons",
        "CBS Sudan projections endorsed by UNFPA.",
        "Projections from the 2008 census; large-scale displacement since April 2023 is not reflected.",
        180, tags=["population"]),
    # ---------------- Food security ----------------
    DatasetSpec(
        "ipc_sdn", "ipc", "Sudan Acute Food Insecurity – IPC country data", "hdx",
        {"package": "sudan-acute-food-insecurity-country-data",
         "resources": [r"^ipc_sdn_area_long\.csv$", r"^ipc_sdn_level1_long\.csv$",
                       r"^ipc_sdn_national_long\.csv$", r"^ipc_sdn\.geojson$"]},
        _HDX + "sudan-acute-food-insecurity-country-data", "CC0", "IPC analysis area (locality / state / national)",
        "per analysis (current, projection, second projection)",
        ["phase population 1-5", "phase percentage", "overall area phase", "analysis period"], "persons / share",
        "IPC Acute Food Insecurity protocols (Technical Manual 3.x), National IPC TWG.",
        "Areas not analysed in a round are absent (not 'Phase 1'). Inaccessible areas may be classified "
        "with reduced evidence. Projections are not observations.", 14, tags=["food_security", "official"]),
    DatasetSpec(
        "fewsnet_ipc_sdn", "fewsnet", "FEWS NET acute food insecurity classifications (CS/ML1/ML2)",
        "fewsnet_fdw", {"country_code": "SD"},
        "https://fdw.fews.net/api/ipcphase?country_code=SD&format=csv&preference=best", "CC BY",
        "FEWS NET livelihood zone / admin units", "~ every 1-4 months",
        ["IPC-compatible phase", "scenario (CS current, ML1 near-term, ML2 medium-term)"], "phase 1-5",
        "FEWS NET IPC-compatible analysis (not an official IPC classification).",
        "IPC-compatible, produced by FEWS NET; distinct from National IPC TWG results. FEWS NET "
        "operations were suspended in 2025, so there are temporal gaps.", 30, tags=["food_security"]),
    DatasetSpec(
        "hapi_food_security", "ocha", "HDX HAPI – Food security (IPC) for Sudan", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Food Security for Sudan"]},
        _HDX + "hdx-hapi-sdn", "CC0 (IPC) via HAPI", "ADM1/ADM2 mapped to COD", "per IPC analysis",
        ["population in phase", "ipc_type"], "persons",
        "HAPI standardises IPC data to COD p-codes.", "Derived from IPC; used for cross-checking only.",
        14, tags=["food_security"]),
    # ---------------- Markets ----------------
    DatasetSpec(
        "wfp_food_prices_sdn", "wfp", "WFP Food Prices for Sudan", "hdx",
        {"package": "wfp-food-prices-for-sudan", "resources": [r"Food Prices", r"Markets"]},
        _HDX + "wfp-food-prices-for-sudan", "CC BY-IGO", "market (point) with ADM1/ADM2", "monthly",
        ["retail/wholesale price by commodity", "market", "currency"], "local currency per unit (SDG/kg etc.)",
        "WFP VAM market monitoring, FAO FPMA, SIFSIA.",
        "Market coverage changes over time; nominal prices in SDG with severe inflation; "
        "conflict has disrupted collection in Darfur/Kordofan.", 30, tags=["markets"]),
    # ---------------- Environment ----------------
    DatasetSpec(
        "wfp_rainfall_sdn", "wfp", "Sudan rainfall indicators at subnational level (CHIRPS)", "hdx",
        {"package": "sdn-rainfall-subnational", "resources": [r"rainfall-subnat-full\.csv"]},
        _HDX + "sdn-rainfall-subnational", "CC BY", "ADM1/ADM2", "dekadal (10-day)",
        ["rainfall", "1-month & 3-month rolling rainfall", "long-term average", "anomaly %"], "mm, %",
        "CHIRPS 2.0 / CHIRPS-GEFS aggregated to admin units by WFP; LTA 1989-2018.",
        "Satellite estimate, not gauge observation. Recent dekads may be preliminary (CHIRPS-Prelim).",
        10, tags=["environment"]),
    DatasetSpec(
        "wfp_ndvi_sdn", "wfp", "Sudan vegetation (NDVI) indicators at subnational level (MODIS)", "hdx",
        {"package": "sdn-ndvi-subnational", "resources": [r"ndvi-subnat-full\.csv"]},
        _HDX + "sdn-ndvi-subnational", "CC BY", "ADM1/ADM2", "dekadal (10-day)",
        ["NDVI", "NDVI long-term average", "NDVI anomaly %"], "index (0-1), %",
        "MODIS Terra/Aqua NDVI aggregated to admin units by WFP; LTA 2002-2018.",
        "Averaged over all land incl. desert; low NDVI in arid north is normal. NDVI is not a direct "
        "food-insecurity measure.", 10, tags=["environment"]),
    DatasetSpec(
        "chirps_monthly_africa", "chc", "CHIRPS v2.0 monthly Africa rasters", "chirps",
        {"product": "CHIRPS-2.0/africa_monthly/tifs"},
        "https://data.chc.ucsb.edu/products/CHIRPS-2.0/africa_monthly/tifs/", "CC BY 4.0 (public domain-like)",
        "0.05° grid", "monthly", ["precipitation"], "mm/month",
        "Climate Hazards Center infrared + station blend.", "Large files; optional raster path.",
        30, enabled=False, tags=["environment", "raster"]),
    # ---------------- Displacement ----------------
    DatasetSpec(
        "iom_dtm_sdn", "iom", "IOM DTM Sudan – IDPs admin 0-2 (from DTM API)", "hdx",
        {"package": "sdn-iom-dtm-from-api", "resources": [r"admin levels 0-2"]},
        _HDX + "sdn-iom-dtm-from-api", "IOM terms (attribution)", "ADM0/ADM1/ADM2", "per DTM round",
        ["number of IDPs", "assessment type", "round"], "persons",
        "DTM Mobility Tracking, key-informant based.",
        "Coverage depends on access; figures are estimates; ADM2 coverage varies by round.",
        30, tags=["displacement"]),
    DatasetSpec(
        "hapi_idps", "ocha", "HDX HAPI – IDPs for Sudan", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Internally-Displaced Persons"]},
        _HDX + "hdx-hapi-sdn", "Various (IOM)", "ADM0-2", "per round", ["population"], "persons",
        "HAPI standardisation of DTM.", "Cross-check only.", 30, tags=["displacement"]),
    DatasetSpec(
        "hapi_refugees", "ocha", "HDX HAPI – Refugees & persons of concern (Sudan)", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Refugees & Persons of Concern"]},
        _HDX + "hdx-hapi-sdn", "CC BY-IGO (UNHCR)", "national", "annual/mid-year",
        ["population by origin/asylum"], "persons", "UNHCR population statistics via HAPI.",
        "National only.", 90, tags=["displacement"]),
    # ---------------- Conflict ----------------
    DatasetSpec(
        "hapi_conflict_events", "acled", "HDX HAPI – Conflict events (ACLED aggregates) for Sudan", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Conflict Events for Sudan"]},
        _HDX + "hdx-hapi-sdn", "ACLED terms of use (aggregated redistribution)", "ADM1/ADM2", "monthly",
        ["events", "fatalities", "event type"], "count",
        "ACLED events aggregated by HDX to admin2-month.",
        "Reporting bias toward accessible/urban areas; fatality counts are conservative estimates. "
        "Event-level coordinates are intentionally not ingested.", 14, tags=["conflict"]),
    DatasetSpec(
        "sudan_shahid_verified", "shahid", "Sudan Shahid – verified incidents (CIR, partners, satellite)",
        "sudan_shahid", {"url": "https://sudan-shahid-public.s3.us-east-1.amazonaws.com/events_su.geojson"},
        "https://sudanshahid.org/", "No licence stated; attribution to C4ADS/CIR/HRH", "ADM2", "monthly",
        ["incidents", "source"], "count",
        "Photos, videos and satellite images of incidents, each located and checked by CIR or a C4ADS partner. "
        "THARA places each incident in a locality by point-in-polygon and keeps only monthly counts per "
        "locality and source.",
        "A count of documented incidents, not of events: it follows how much footage is found and checked, "
        "which fell sharply after 2024 and jumped in Sep 2024 with one partner batch. A month with no incidents "
        "is not a quiet month. Not used by any model. ACLED rows on the map are excluded.",
        14, sensitive=True, tags=["conflict"]),
    # ---------------- Humanitarian context ----------------
    DatasetSpec(
        "hapi_humanitarian_needs", "ocha", "HDX HAPI – Humanitarian needs (HNO) for Sudan", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Humanitarian Needs for Sudan"]},
        _HDX + "hdx-hapi-sdn", "Various (OCHA)", "ADM1/ADM2", "annual (HNO cycle)",
        ["people in need by sector", "population status"], "persons",
        "OCHA HNO/HRP JIAF.", "Planning figures, not measurements.", 90, tags=["humanitarian"]),
    DatasetSpec(
        "hapi_national_risk", "ocha", "HDX HAPI – INFORM national risk (Sudan)", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"National Risk for Sudan"]},
        _HDX + "hdx-hapi-sdn", "INFORM", "national", "annual", ["INFORM risk class/score"], "index 0-10",
        "INFORM Risk Index.", "National composite.", 180, tags=["humanitarian"]),
    DatasetSpec(
        "hapi_poverty", "ocha", "HDX HAPI – Poverty rate (OPHI MPI) for Sudan", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Poverty Rate for Sudan"]},
        _HDX + "hdx-hapi-sdn", "OPHI", "ADM1", "survey year", ["MPI", "headcount ratio"], "ratio",
        "Global MPI (OPHI).", "Based on pre-war surveys (2014).", 365, tags=["socioeconomic"]),
    # ---------------- Health and humanitarian access ----------------
    DatasetSpec(
        "insecurity_insight_sdn", "insecurity_insight",
        "Insecurity Insight – attacks on health care, aid workers, water and food systems (Sudan)", "hdx",
        {"package": "sudan-violence-against-civilians-and-vital-civilian-facilities",
         "resources": [r"Attacks on Health Care Incident Data", r"Aid Worker KIKA Incident Data",
                       r"Water Systems Incident Data", r"Food Systems Incident Data"]},
        _HDX + "sudan-violence-against-civilians-and-vital-civilian-facilities", "CC BY-SA 4.0", "ADM1", "monthly",
        ["incidents", "health workers killed", "aid workers killed"], "count",
        "Incidents compiled from news, partner and social-media reports. THARA counts incidents per state and month.",
        "Reported incidents only, so counts follow reporting as well as events. Coordinates are censored by the "
        "provider, so nothing below state level exists. Inside the coverage window a state-month with nothing "
        "reported counts as 0 reported incidents; under-reporting is likely where access is lost.", 30,
        tags=["health", "access"]),
    DatasetSpec(
        "heigit_health_access_sdn", "heigit", "HeiGIT – population within travel time of hospitals and primary care",
        "hdx", {"package": "sudan-accessibility-indicators",
                "resources": [r"hospitals_access_wide", r"primary_healthcare_access_wide"]},
        _HDX + "sudan-accessibility-indicators", "CC BY-SA 4.0", "ADM2", "static (Feb 2026)",
        ["population share within 30/60/120 min"], "share",
        "Driving-time isochrones from OpenStreetMap facilities and roads, intersected with population, per locality.",
        "Potential access to facilities mapped in OpenStreetMap: it does not know which facilities still work "
        "after damage, looting or staff flight, so it is a pre-shock baseline, not current access.", 365,
        tags=["health"]),
    DatasetSpec(
        "ocha_3w_sdn", "ocha", "OCHA Sudan 3W – organisations reporting activity per locality and month", "ocha_3w",
        {"package": "sudan-operational-presence", "years": [2024, 2025, 2026]},
        _HDX + "sudan-operational-presence", "CC BY 4.0", "ADM2", "monthly",
        ["organisations reporting", "by cluster"], "count",
        "OCHA's consolidated HRP response-monitoring 3W: which organisations reported activities in each locality "
        "and month, by cluster. THARA keeps only counts of distinct organisations.",
        "Counts organisations that reported, so late or missing reports lower the count as well as real "
        "withdrawal. The latest months are often revised upward in the next release.", 30, tags=["access"]),
    DatasetSpec(
        "hapi_funding_sdn", "ocha", "HDX HAPI – Humanitarian funding (FTS) for Sudan", "hdx",
        {"package": "hdx-hapi-sdn", "resources": [r"Funding for Sudan"]},
        _HDX + "hdx-hapi-sdn", "CC BY-IGO", "national", "annual",
        ["requirements", "funding", "coverage"], "USD",
        "OCHA Financial Tracking Service: appeal requirements and funding received.",
        "National only; funding is reported with a lag and keeps rising after the year ends.", 30,
        tags=["access"]),
    DatasetSpec(
        "worldpop_sdn", "worldpop", "WorldPop constrained population counts, 1 km (Sudan)", "hdx",
        {"package": "worldpop-population-counts-2015-2030-sdn", "resources": [r"sdn_pop_20(2[0-9]|30)_cn_1km\.tif$"]},
        _HDX + "worldpop-population-counts-2015-2030-sdn", "CC BY 4.0", "ADM2 (zonal sum of 1 km grid)", "annual",
        ["population"], "persons",
        "WorldPop top-down constrained estimates (building footprints, covariates), summed over each locality.",
        "A modelled projection: like COD-PS it does not reflect displacement since April 2023. Used as a second "
        "baseline and to show where the two baselines disagree.", 180, tags=["population"]),
    # ---------------- Agriculture / FAO ----------------
    DatasetSpec(
        "faostat_qcl_sdn", "fao", "FAOSTAT Crops and livestock products – Sudan", "hdx",
        {"package": "sdn-faostat-crops-livestock-production", "resources": [r"crops_livestock_products\.csv"]},
        _HDX + "sdn-faostat-crops-livestock-production", "CC BY-IGO", "national", "annual",
        ["production", "area harvested", "yield"], "t, ha, kg/ha",
        "FAOSTAT QCL domain (official + FAO estimates).",
        "National only. Sudan series is split: 'Sudan (former)' to 2011 and 'Sudan' from 2012; "
        "values flagged as FAO estimates/imputations are retained with flags.", 180, tags=["agriculture"]),
    DatasetSpec(
        "faostat_fs_sdn", "fao", "FAOSTAT Suite of Food Security Indicators – Sudan", "hdx",
        {"package": "sdn-faostat-food-security-indicators", "resources": [r"food_security_indicators\.csv"]},
        _HDX + "sdn-faostat-food-security-indicators", "CC BY-IGO", "national", "annual / 3-yr average",
        ["prevalence of undernourishment", "cereal import dependency", "FIES prevalence"], "% / kcal",
        "FAOSTAT FS domain.", "National, often 3-year averages.", 180, tags=["agriculture", "food_security"]),
    DatasetSpec(
        "faostat_bulk_qcl", "fao", "FAOSTAT bulk Production (Africa normalized)", "faostat_bulk",
        {"file": "Production_Crops_Livestock_E_Africa.zip", "area_codes": [276, 206]},
        "https://bulks-faostat.fao.org/production/", "CC BY-IGO", "national", "annual",
        ["production", "area harvested", "yield"], "t, ha, kg/ha", "FAOSTAT bulk download.",
        "Primary source for post-2011 Sudan (area code 276); HDX mirror ends at 2011.", 180, tags=["agriculture"]),
    # ---------------- Agriculture: cropland-masked vegetation & weather (JRC ASAP) ----------------
    DatasetSpec(
        "asap_cropland_sdn", "jrc", "JRC ASAP crop- and rangeland-masked indicators for Sudan (GAUL2)", "asap",
        {"asap0_id": 165, "boundaries": "gaul2_asap_v06.zip", "variables": [
            {"slug": "fpar_z_crop", "variable_id": 220, "class_id": 1, "classesset_id": 2, "sensor_id": 3},
            {"slug": "fparc_z_crop_season", "variable_id": 240, "class_id": 1, "classesset_id": 1, "sensor_id": 3},
            {"slug": "fpar_z_rangeland", "variable_id": 220, "class_id": 2, "classesset_id": 2, "sensor_id": 3},
            {"slug": "spi3_crop", "variable_id": 40, "class_id": 1, "classesset_id": 2, "sensor_id": 4},
            {"slug": "rain_crop", "variable_id": 10, "class_id": 1, "classesset_id": 2, "sensor_id": 4},
            {"slug": "wsi_z_crop_season", "variable_id": 160, "class_id": 1, "classesset_id": 1, "sensor_id": 5}]},
        "https://agricultural-production-hotspots.ec.europa.eu/download.php",
        "© European Union (JRC), reuse with attribution (Decision 2011/833/EU)",
        "ASAP GAUL2 units (≈ COD localities; mapped by area overlap)", "dekadal (10-day)",
        ["FPAR z-score over cropland", "cumulative-season FPAR z-score over cropland", "FPAR z-score over rangeland",
         "SPI-3 over cropland", "rainfall over cropland", "water satisfaction index z-score (crops)",
         "cropland and rangeland area per unit"], "z-score / mm / index",
        "JRC ASAP: MODIS/VIIRS FPAR, CHIRPS/ECMWF rainfall and a crop water-balance model, averaged over the "
        "ASAP v04 crop mask (area fraction, ~500 m) or rangeland mask within each unit.",
        "The crop mask is static (v04, 2023) and does not track war-time abandonment or expansion of fields. "
        "Units with no cropland in the mask have no crop statistics. z-scores are relative to each unit's own "
        "history, so they describe vegetation conditions, not food security.", 10,
        tags=["agriculture", "environment"]),
    # ---------------- Agriculture: subnational crop production (FEWS NET Data Warehouse) ----------------
    DatasetSpec(
        "fewsnet_crop_production_sdn", "fewsnet", "Sudan crop production statistics by state (FEWS NET FDW)",
        "fewsnet_crop", {"country_code": "SD"},
        "https://fdw.fews.net/api/cropproductionindicatorvalue/?country_code=SD&format=csv", "CC BY (FEWS NET)",
        "state (ADM1), by production system (traditional rainfed, mechanized rainfed, irrigated)",
        "annual, by season (main, winter)",
        ["area planted", "area harvested", "quantity produced", "yield"], "ha, t, t/ha",
        "Federal Ministry of Agriculture and Forestry final production estimates and FAO Crop and Food Supply "
        "Assessment Mission (CFSAM) figures, compiled by FEWS NET.",
        "State boundaries changed in 1994, 2005, 2012 and 2013: only seasons reported on the current 18-state "
        "boundary sets (FEWS NET FNID sets SD2013, SD2014, SD2020) are mapped to current p-codes; earlier rows are "
        "kept with their historical unit names. Pre-2011 rows include South Sudan. War-time estimates rely on "
        "limited field access.", 90, tags=["agriculture"]),
    # ---------------- Nutrition ----------------
    DatasetSpec(
        "unicef_gam_caseload_sdn", "unicef", "Sudan under-5 acute malnutrition (GAM/SAM/MAM) caseloads by locality",
        "hdx", {"package": "gam-mam-and-sam-based-on-muac-measurements", "resources": [r"U5[\s_-]*GAM\.xlsx"]},
        _HDX + "gam-mam-and-sam-based-on-muac-measurements", "CC BY", "ADM2 (locality p-codes)", "annual (2022, 2025)",
        ["children under 5 with global, severe and moderate acute malnutrition"], "children",
        "Nutrition Cluster / UNICEF caseload estimates (prevalence × population, including MUAC screening "
        "results), used for humanitarian planning.",
        "Planning estimates, not survey prevalence. Caseloads depend on the population figures and the incidence "
        "factor used, so they are not comparable across years without the underlying method and must not be "
        "divided by another population source to obtain a rate.", 180, tags=["nutrition", "humanitarian"]),
    DatasetSpec(
        "s3m_ii_sdn_2018", "unicef", "Sudan S3M II national nutrition survey 2018 (locality estimates)", "hdx",
        {"package": "simple-spatial-survey-method-s3m-ii-for-sudan-2018", "resources": [r"S3M II results"]},
        _HDX + "simple-spatial-survey-method-s3m-ii-for-sudan-2018", "CC0", "ADM2 (2018 locality names) and ADM1",
        "one survey (2018)",
        ["wasting (WHZ < −2, < −3)", "stunting (HAZ < −2)", "maternal MUAC < 21 cm", "with 95% confidence limits"],
        "% of children 6-59 months (or women)",
        "Simple Spatial Survey Method (S3M) by the Federal Ministry of Health and UNICEF; anthropometry measured "
        "in households, estimates by locality with 95% intervals.",
        "Pre-war baseline (2018). It describes nutrition before the April 2023 war and must not be read as current "
        "status. Locality names follow the 2018 administrative list and are matched to current p-codes by name.",
        3650, tags=["nutrition"]),
    # ---------------- Socioeconomic ----------------
    DatasetSpec(
        "wb_wdi_sdn", "worldbank", "World Development Indicators – Sudan", "worldbank",
        {"indicators": {
            "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
            "PA.NUS.FCRF": "Official exchange rate (LCU per US$, period average)",
            "SP.POP.TOTL": "Population, total",
            "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
            "SI.POV.DDAY": "Poverty headcount ratio at $2.15 a day (2017 PPP) (% of population)",
            "SN.ITK.DEFC.ZS": "Prevalence of undernourishment (% of population)",
            "AG.PRD.CREL.MT": "Cereal production (metric tons)",
            "AG.YLD.CREL.KG": "Cereal yield (kg per hectare)",
            "SH.STA.WAST.ZS": "Prevalence of wasting, weight for height (% of children under 5)",
            "SH.STA.STNT.ZS": "Prevalence of stunting, height for age (% of children under 5)",
            "SH.DYN.MORT": "Mortality rate, under-5 (per 1,000 live births)",
            "SP.DYN.IMRT.IN": "Mortality rate, infant (per 1,000 live births)",
            "SP.DYN.CDRT.IN": "Death rate, crude (per 1,000 people)",
            "TM.VAL.FOOD.ZS.UN": "Food imports (% of merchandise imports)",
        }},
        "https://api.worldbank.org/v2/country/SDN/indicator/", "CC BY 4.0", "national", "annual",
        ["inflation", "exchange rate", "population", "GDP per capita", "poverty", "undernourishment",
         "cereal production & yield", "wasting", "stunting", "food imports", "under-5, infant and crude "
         "mortality"], "various",
        "World Bank WDI compilation (mortality: UN IGME and UN WPP modelled estimates).",
        "National only; many series end before 2023. Mortality rates are modelled annual estimates, not crisis "
        "mortality surveillance, and cannot indicate famine-level mortality in any locality.", 90,
        tags=["socioeconomic"]),
    # ---------------- Credentialed (optional) ----------------
    DatasetSpec(
        "ipc_api", "ipc", "IPC API (population & areas)", "ipc_api", {"country": "SD"},
        "https://api.ipcinfo.org/", "IPC terms", "IPC analysis area", "per analysis",
        ["phase populations"], "persons", "IPC API.", "Requires IPC_API_KEY.", 14,
        access="credentials", enabled=False, tags=["food_security", "official"]),
    DatasetSpec(
        "acled_events", "acled", "ACLED event-level data (API)", "acled_api", {"country": "Sudan"},
        "https://acleddata.com/", "ACLED EULA", "event (point)", "daily", ["events", "fatalities"], "count",
        "ACLED.", "Requires a myACLED account (ACLED_EMAIL, ACLED_PASSWORD; OAuth). Event points are aggregated to "
                    "admin2-month before storage; coordinates are never exposed by the API.", 7,
        access="credentials", enabled=False, sensitive=True, tags=["conflict"]),
    DatasetSpec(
        "nasa_imerg", "nasa", "GPM IMERG Final monthly precipitation", "earthdata",
        {"short_name": "GPM_3IMERGM"}, "https://gpm.nasa.gov/data/imerg", "NASA open data",
        "0.1° grid", "monthly", ["precipitation"], "mm/hr", "GPM IMERG V07.",
        "Requires EARTHDATA_TOKEN. CHIRPS-based WFP aggregates are used by default.", 30,
        access="credentials", enabled=False, tags=["environment", "raster"]),
]

DATASET_INDEX = {d.dataset_id: d for d in DATASETS}
SOURCE_INDEX = {s.source_id: s for s in SOURCES}
