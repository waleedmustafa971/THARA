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
    Source("worldbank", "World Bank", "World Development Indicators",
           "https://data.worldbank.org/country/sudan", "open", "WDI API v2."),
    Source("chc", "Climate Hazards Center, UCSB", "CHIRPS precipitation",
           "https://www.chc.ucsb.edu/data/chirps", "open", "Raw rasters; WFP admin2 aggregates used by default."),
    Source("nasa", "NASA Earthdata", "GPM IMERG / MODIS",
           "https://www.earthdata.nasa.gov/", "credentials", "Requires Earthdata Login token."),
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
            "TM.VAL.FOOD.ZS.UN": "Food imports (% of merchandise imports)",
        }},
        "https://api.worldbank.org/v2/country/SDN/indicator/", "CC BY 4.0", "national", "annual",
        ["inflation", "exchange rate", "population", "GDP per capita", "poverty", "undernourishment",
         "cereal production & yield", "wasting", "stunting", "food imports"], "various",
        "World Bank WDI compilation.", "National only; many series end before 2023.", 90,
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
        "ACLED.", "Requires registration (ACLED_EMAIL, ACLED_API_KEY). Event points are aggregated to "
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
