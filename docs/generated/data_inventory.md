# Data inventory (generated 2026-12-15T05:40:54+00:00)

## Sources

| source_id | provider | name | homepage | access | notes |
|---|---|---|---|---|---|
| ipc | IPC Global Partnership | Integrated Food Security Phase Classification | https://www.ipcinfo.org/ | mixed | Official IPC data published on HDX (CC0). The IPC API (api.ipcinfo.org) requires a key. |
| fewsnet | FEWS NET (USAID) | Famine Early Warning Systems Network | https://fews.net/sudan | open | FEWS NET Data Warehouse (fdw.fews.net) public API. |
| wfp | World Food Programme | WFP VAM / HungerMap / DataViz | https://www.wfp.org/ | open | Food prices, rainfall & NDVI subnational aggregates via HDX. |
| fao | Food and Agriculture Organization | FAOSTAT / GIEWS | https://www.fao.org/faostat/ | open | FAOSTAT REST API returned HTTP 521 during discovery; bulk files and HDX mirrors used instead. |
| ocha | UN OCHA | Common Operational Datasets & HDX HAPI | https://data.humdata.org/ | open | COD-AB boundaries, COD-PS population, HAPI exports. |
| iom | International Organization for Migration | Displacement Tracking Matrix | https://dtm.iom.int/sudan | open | DTM admin 0-2 aggregates via HDX. |
| acled | ACLED | Armed Conflict Location & Event Data | https://acleddata.com/ | mixed | Event-level data requires registration & license acceptance; THARA uses only the public monthly admin-aggregated counts redistributed via HDX/HAPI. |
| shahid | C4ADS, Centre for Information Resilience & Sudan Human Rights Hub | Sudan Shahid map | https://sudanshahid.org/ | open | Verified photo/video, satellite and partner-network incidents since April 2023, published as one public GeoJSON file (no documented API, no stated licence). The map also shows ACLED events; THARA drops those rows. |
| worldbank | World Bank | World Development Indicators | https://data.worldbank.org/country/sudan | open | WDI API v2. |
| chc | Climate Hazards Center, UCSB | CHIRPS precipitation | https://www.chc.ucsb.edu/data/chirps | open | Raw rasters; WFP admin2 aggregates used by default. |
| nasa | NASA Earthdata | GPM IMERG / MODIS | https://www.earthdata.nasa.gov/ | credentials | Requires Earthdata Login token. |
| jrc | European Commission Joint Research Centre | ASAP – Anomaly hotSpots of Agricultural Production | https://agricultural-production-hotspots.ec.europa.eu/ | open | Crop- and rangeland-masked 10-day indicator statistics per GAUL2 unit; © European Union, reuse authorised with attribution (Commission Decision 2011/833/EU). |
| unicef | UNICEF Sudan / Nutrition Cluster | Child nutrition estimates and surveys | https://www.unicef.org/sudan/ | open | Locality-level malnutrition data published on HDX. |
| worldpop | WorldPop (University of Southampton) | Gridded population estimates | https://www.worldpop.org/ | open | Constrained 1 km population counts per year (CC BY 4.0). |
| insecurity_insight | Insecurity Insight | Security in Numbers Database (SiND) | https://insecurityinsight.org/ | open | Attacks on health care, aid workers, water and food systems. Coordinates are censored by the provider; THARA uses state and month only (CC BY-SA 4.0). |
| heigit | Heidelberg Institute for Geoinformation Technology | Accessibility indicators | https://heigit.org/ | open | Population within travel-time bands of hospitals and primary health care, per locality (CC BY-SA 4.0). |
| copernicus | Copernicus Data Space | Sentinel / land products | https://dataspace.copernicus.eu/ | credentials | Requires account; connector not enabled. |

## Datasets

| dataset_id | source_id | access | enabled | license | last_status | last_snapshot | observation_start | observation_end | n_observations | update_policy_days |
|---|---|---|---|---|---|---|---|---|---|---|
| acled_events | acled | credentials | False | ACLED EULA |  |  |  |  |  | 7 |
| hapi_conflict_events | acled | open | True | ACLED terms of use (aggregated redistribution) | success | 20261214T045738Z | 1997-01-01 00:00:00 | 2026-11-01 00:00:00 | 407106 | 14 |
| chirps_monthly_africa | chc | open | False | CC BY 4.0 (public domain-like) |  |  |  |  |  | 30 |
| faostat_bulk_qcl | fao | open | True | CC BY-IGO | success | 20261204T054551Z | 2012-01-01 00:00:00 | 2024-01-01 00:00:00 | 3467 | 180 |
| faostat_fs_sdn | fao | open | True | CC BY-IGO | success | 20261204T054210Z | 2000-01-01 00:00:00 | 2025-01-01 00:00:00 | 863 | 180 |
| faostat_qcl_sdn | fao | open | True | CC BY-IGO | success | 20261204T054202Z | 1961-01-01 00:00:00 | 2011-01-01 00:00:00 | 13759 | 180 |
| fewsnet_crop_production_sdn | fewsnet | open | True | CC BY (FEWS NET) | success | 20261205T053742Z | 1975-10-31 00:00:00 | 2026-03-31 00:00:00 | 18456 | 90 |
| fewsnet_ipc_sdn | fewsnet | open | True | CC BY | success | 20261214T045620Z | 2018-12-01 00:00:00 | 2026-10-01 00:00:00 | 9157 | 30 |
| heigit_health_access_sdn | heigit | open | True | CC BY-SA 4.0 | success | 20261215T050358Z | 2026-02-01 00:00:00 | 2026-02-01 00:00:00 | 861 | 365 |
| insecurity_insight_sdn | insecurity_insight | open | True | CC BY-SA 4.0 | success | 20261215T050304Z | 1998-06-01 00:00:00 | 2026-11-01 00:00:00 | 2097 | 30 |
| iom_dtm_sdn | iom | open | True | IOM terms (attribution) | success | 20261214T045721Z | 2010-06-30 00:00:00 | 2026-10-31 00:00:00 | 68169 | 30 |
| ipc_api | ipc | credentials | False | IPC terms |  |  |  |  |  | 14 |
| ipc_sdn | ipc | open | True | CC0 | success | 20261214T045541Z | 2021-04-01 00:00:00 | 2026-10-01 00:00:00 | 60123 | 14 |
| asap_cropland_sdn | jrc | open | True | © European Union (JRC), reuse with attribution (Decision 2011/833/EU) | error | 20261205T050946Z | 1989-01-01 00:00:00 | 2026-11-01 00:00:00 | 385232 | 10 |
| nasa_imerg | nasa | credentials | False | NASA open data |  |  |  |  |  | 30 |
| cod_ab_sdn | ocha | open | True | CC BY-IGO | success | 20261204T053917Z |  |  |  | 90 |
| cod_ps_sdn | ocha | open | True | CC BY | success | 20261204T053922Z | 2024-07-01 00:00:00 | 2025-07-01 00:00:00 | 414 | 180 |
| hapi_food_security | ocha | open | True | CC0 (IPC) via HAPI | success | 20261214T045626Z |  |  |  | 14 |
| hapi_funding_sdn | ocha | open | True | CC BY-IGO | success | 20261215T050425Z | 2000-01-01 00:00:00 | 2026-01-01 00:00:00 | 81 | 30 |
| hapi_humanitarian_needs | ocha | open | True | Various (OCHA) | success | 20261204T054131Z | 2024-01-01 00:00:00 | 2026-01-01 00:00:00 | 9114 | 90 |
| hapi_idps | ocha | open | True | Various (IOM) | success | 20261214T045731Z |  |  |  | 30 |
| hapi_national_risk | ocha | open | True | INFORM | success | 20261204T054154Z | 2025-01-01 00:00:00 | 2025-01-01 00:00:00 | 5 | 180 |
| hapi_poverty | ocha | open | True | OPHI | success | 20261204T054158Z | 2010-01-01 00:00:00 | 2014-01-01 00:00:00 | 100 | 365 |
| hapi_refugees | ocha | open | True | CC BY-IGO (UNHCR) | success | 20261204T054101Z | 2001-01-01 00:00:00 | 2025-01-01 00:00:00 | 132 | 90 |
| ocha_3w_sdn | ocha | open | True | CC BY 4.0 | success | 20261215T050826Z | 2024-01-01 00:00:00 | 2026-07-01 00:00:00 | 29295 | 30 |
| sudan_shahid_verified | shahid | open | True | No licence stated; attribution to C4ADS/CIR/HRH | success | 20261215T043441Z | 2023-04-01 00:00:00 | 2026-08-01 00:00:00 | 909 | 14 |
| s3m_ii_sdn_2018 | unicef | open | True | CC0 | success | 20261205T053753Z | 2018-01-01 00:00:00 | 2018-01-01 00:00:00 | 1632 | 3650 |
| unicef_gam_caseload_sdn | unicef | open | True | CC BY | success | 20261205T053746Z | 2022-01-01 00:00:00 | 2025-01-01 00:00:00 | 1131 | 180 |
| wfp_food_prices_sdn | wfp | open | True | CC BY-IGO | success | 20261214T045648Z | 2001-01-01 00:00:00 | 2026-11-01 00:00:00 | 47299 | 30 |
| wfp_ndvi_sdn | wfp | open | True | CC BY | success | 20261214T045711Z | 2002-07-01 00:00:00 | 2026-11-01 00:00:00 | 160857 | 10 |
| wfp_rainfall_sdn | wfp | open | True | CC BY | success | 20261214T045656Z | 1981-01-01 00:00:00 | 2026-11-01 00:00:00 | 603900 | 10 |
| wb_wdi_sdn | worldbank | open | True | CC BY 4.0 | success | 20261205T053757Z | 1960-01-01 00:00:00 | 2025-01-01 00:00:00 | 644 | 90 |
| worldpop_sdn | worldpop | open | True | CC BY 4.0 | success | 20261215T050438Z | 2020-01-01 00:00:00 | 2030-01-01 00:00:00 | 2299 | 180 |

## Not run (disabled / credentials required)

| dataset_id | access | enabled | limitations |
|---|---|---|---|
| chirps_monthly_africa | open | False | Large files; optional raster path. |
| ipc_api | credentials | False | Requires IPC_API_KEY. |
| acled_events | credentials | False | Requires a myACLED account (ACLED_EMAIL, ACLED_PASSWORD; OAuth). Event points are aggregated to admin2-month before storage; coordinates are never exposed by the API. |
| nasa_imerg | credentials | False | Requires EARTHDATA_TOKEN. CHIRPS-based WFP aggregates are used by default. |

## Ingestion runs

| dataset_id | status | n |
|---|---|---|
| asap_cropland_sdn | error | 2 |
| asap_cropland_sdn | success | 1 |
| cod_ab_sdn | success | 1 |
| cod_ps_sdn | success | 1 |
| faostat_bulk_qcl | success | 1 |
| faostat_fs_sdn | success | 1 |
| faostat_qcl_sdn | success | 1 |
| fewsnet_crop_production_sdn | success | 1 |
| fewsnet_ipc_sdn | success | 2 |
| hapi_conflict_events | success | 2 |
| hapi_food_security | success | 2 |
| hapi_funding_sdn | success | 1 |
| hapi_humanitarian_needs | success | 1 |
| hapi_idps | success | 2 |
| hapi_national_risk | success | 1 |
| hapi_poverty | success | 1 |
| hapi_refugees | success | 1 |
| heigit_health_access_sdn | success | 1 |
| insecurity_insight_sdn | success | 1 |
| iom_dtm_sdn | success | 2 |
| ipc_sdn | success | 2 |
| ocha_3w_sdn | success | 2 |
| s3m_ii_sdn_2018 | success | 1 |
| sudan_shahid_verified | success | 1 |
| unicef_gam_caseload_sdn | success | 1 |
| wb_wdi_sdn | success | 2 |
| wfp_food_prices_sdn | success | 2 |
| wfp_ndvi_sdn | success | 2 |
| wfp_rainfall_sdn | success | 2 |
| worldpop_sdn | success | 1 |

## Raw files (latest snapshot)

| dataset_id | snapshot | file | bytes | sha256 | url |
|---|---|---|---|---|---|
| cod_ab_sdn | 20261204T053917Z | sdn_admin_boundaries.geojson.zip | 1200093 | 75330d4e12e53f96… | https://data.humdata.org/dataset/a66a4b6c-92de-4507-9546-aa1900474180/resource/018af991-4aa7-4043-a0d5-e429a55851fb/download/sdn_admin_boundaries.geojson.zip |
| cod_ps_sdn | 20261204T053922Z | sdn_admpop_adm2_2025.csv | 73898 | c9aff1b567d29d7e… | https://data.humdata.org/dataset/f4d30e65-a162-437a-a35d-d81b99723bd6/resource/f340a059-e3e5-40fd-8577-e4cac8d4aa33/download/sdn_admpop_adm2_2025.csv |
| cod_ps_sdn | 20261204T053922Z | sdn_admpop_adm1_2025.csv | 7987 | 220cb557dffc9f34… | https://data.humdata.org/dataset/f4d30e65-a162-437a-a35d-d81b99723bd6/resource/2a4ae1be-dd48-4ea1-8240-29622d7fdc6b/download/sdn_admpop_adm1_2025.csv |
| cod_ps_sdn | 20261204T053922Z | sdn_admpop_adm0_2025.csv | 919 | 80481f75d012f452… | https://data.humdata.org/dataset/f4d30e65-a162-437a-a35d-d81b99723bd6/resource/18dfaccd-3c7f-48a7-8527-28d287eed3a4/download/sdn_admpop_adm0_2025.csv |
| cod_ps_sdn | 20261204T053922Z | sdn_admpop_adm0_2024.csv | 923 | 4402cef93a4f6af2… | https://data.humdata.org/dataset/f4d30e65-a162-437a-a35d-d81b99723bd6/resource/f46869a8-8a6e-42b5-8b60-bffd27915571/download/sdn_admpop_adm0_2024.csv |
| cod_ps_sdn | 20261204T053922Z | sdn_admpop_adm1_2024.csv | 8988 | 0019fd894df3a437… | https://data.humdata.org/dataset/f4d30e65-a162-437a-a35d-d81b99723bd6/resource/3002fea7-81c6-4781-b73c-00e4c41c52ac/download/sdn_admpop_adm1_2024.csv |
| cod_ps_sdn | 20261204T053922Z | sdn_admpop_adm2_2024.csv | 74082 | de838817e6361c45… | https://data.humdata.org/dataset/f4d30e65-a162-437a-a35d-d81b99723bd6/resource/2c927242-2834-4735-a1f3-aeab692a240a/download/sdn_admpop_adm2_2024.csv |
| ipc_sdn | 20261214T045541Z | ipc_sdn_area_long.csv | 2569367 | f67563eb5dceaf40… | https://data.humdata.org/dataset/d21ca2c3-6675-4463-bcb1-ff713c60fcb0/resource/aa8cbcc4-0024-4016-91f6-dfe4ad8c9385/download/ipc_sdn_area_long.csv |
| ipc_sdn | 20261214T045541Z | ipc_sdn_level1_long.csv | 230053 | e947d74c1843f602… | https://data.humdata.org/dataset/d21ca2c3-6675-4463-bcb1-ff713c60fcb0/resource/fa5e4cae-fb61-48c7-aa7b-74fb10551f26/download/ipc_sdn_level1_long.csv |
| ipc_sdn | 20261214T045541Z | ipc_sdn_national_long.csv | 11087 | 4f3902ed595a89c3… | https://data.humdata.org/dataset/d21ca2c3-6675-4463-bcb1-ff713c60fcb0/resource/794f1edc-5456-4247-a7e6-fc830733e53e/download/ipc_sdn_national_long.csv |
| ipc_sdn | 20261214T045541Z | ipc_sdn.geojson | 801966 | 94c9f2172b03fd30… | https://data.humdata.org/dataset/d21ca2c3-6675-4463-bcb1-ff713c60fcb0/resource/34bc177a-344f-4894-837e-86fea689e3b5/download/ipc_sdn.geojson |
| fewsnet_ipc_sdn | 20261214T045620Z | fewsnet_ipcphase_sd.csv | 6074689 | 9f126251a623edb7… | https://fdw.fews.net/api/ipcphase/ |
| hapi_food_security | 20261214T045626Z | hdx_hapi_food_security_sdn.csv | 3215840 | 3be4a068f6de9970… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/ea185f40-494e-4209-9cf0-caf436172da6/download/hdx_hapi_food_security_sdn.csv |
| wfp_food_prices_sdn | 20261214T045648Z | wfp_food_prices_sdn.csv | 2987886 | 67ef03cb2c26adfe… | https://data.humdata.org/dataset/369e003b-f0af-4e48-99d7-34fc85b44635/resource/8fea18b2-615f-4af5-9bd5-85cc31a25ffd/download/wfp_food_prices_sdn.csv |
| wfp_food_prices_sdn | 20261214T045648Z | wfp_markets_sdn.csv | 5760 | b8938eb88ab922c0… | https://data.humdata.org/dataset/369e003b-f0af-4e48-99d7-34fc85b44635/resource/6bc993a6-0c4b-47bc-b757-af220aa5f00f/download/wfp_markets_sdn.csv |
| wfp_rainfall_sdn | 20261214T045656Z | sdn-rainfall-subnat-full.csv | 36495469 | 345acc06e954150e… | https://data.humdata.org/dataset/139b7e9c-3c40-49e0-a44e-0eed6dad46d2/resource/e30c357b-05c3-44f1-97f1-1775726ce57c/download/sdn-rainfall-subnat-full.csv |
| wfp_ndvi_sdn | 20261214T045711Z | sdn-ndvi-subnat-full.csv | 10910837 | 86c72afdce8425b4… | https://data.humdata.org/dataset/bd75b57a-96c9-4a06-a52e-e8c280e3b076/resource/83a096c9-f9c9-4710-8e36-d3700eb75866/download/sdn-ndvi-subnat-full.csv |
| iom_dtm_sdn | 20261214T045721Z | sdn-iom-dtm-from-api-admin-0-to-2.csv | 10740265 | f7b3968f0d6a49a0… | https://data.humdata.org/dataset/0cd7f533-37cd-4b54-a7ba-994e7b36d272/resource/ca01bea5-8b89-4838-8cdc-37fec81be136/download/sdn-iom-dtm-from-api-admin-0-to-2.csv |
| hapi_idps | 20261214T045731Z | hdx_hapi_idps_sdn.csv | 464 | b523b9b41e854671… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/17760c0d-ed8c-4fbc-a95f-53f104a5f3d2/download/hdx_hapi_idps_sdn.csv |
| hapi_refugees | 20261204T054101Z | hdx_hapi_refugees_sdn.csv | 3923752 | 2671a53fffea3fe2… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/b3398d52-1ab2-426b-b2d4-148aec70f986/download/hdx_hapi_refugees_sdn.csv |
| hapi_conflict_events | 20261214T045738Z | hdx_hapi_conflict_event_sdn.csv | 24844788 | 0b490cbd02eb2bb2… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/d6c17883-6ff8-455b-acbb-91011ac8c161/download/hdx_hapi_conflict_event_sdn.csv |
| sudan_shahid_verified | 20261215T043441Z | sudan_shahid_adm2_month.json | 76364 | 969811c7368cbb89… | https://sudan-shahid-public.s3.us-east-1.amazonaws.com/events_su.geojson |
| hapi_humanitarian_needs | 20261204T054131Z | hdx_hapi_humanitarian_needs_sdn.csv | 10715725 | 5129e953aea3ca91… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/b028496e-c210-4515-b24b-cb32ab76a8d7/download/hdx_hapi_humanitarian_needs_sdn.csv |
| hapi_national_risk | 20261204T054154Z | hdx_hapi_national_risk_sdn.csv | 290 | 8e052ccf8783d720… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/62640929-8799-4265-b522-485fd928024a/download/hdx_hapi_national_risk_sdn.csv |
| hapi_poverty | 20261204T054158Z | hdx_hapi_poverty_rate_sdn.csv | 2069 | 64564ede1b6011da… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/a4c2befa-f463-49b9-a1b4-eaf9a1a1320d/download/hdx_hapi_poverty_rate_sdn.csv |
| insecurity_insight_sdn | 20261215T050304Z | 2016-2026-sdn-attacks-on-health-care-incident-data.xlsx | 132886 | c473ce176e358219… | https://data.humdata.org/dataset/681c1690-6c99-4c66-842c-0ab99a731af4/resource/cd122a85-70ed-471a-a631-193f92c72b26/download/2016-2026-sdn-attacks-on-health-care-incident-data.xlsx |
| insecurity_insight_sdn | 20261215T050304Z | 1997-2026-sdn-aid-worker-kika-incident-data.xlsx | 68344 | 1575017f345c4875… | https://data.humdata.org/dataset/681c1690-6c99-4c66-842c-0ab99a731af4/resource/d9b25ab9-c1c9-4576-8dd4-4c55e53957fe/download/1997-2026-sdn-aid-worker-kika-incident-data.xlsx |
| insecurity_insight_sdn | 20261215T050304Z | 2025-2026-sdn-conflict-related-incidents-affecting-water-systems-incident-data.xlsx | 8990 | 4f670f5454da0459… | https://data.humdata.org/dataset/681c1690-6c99-4c66-842c-0ab99a731af4/resource/478e9cf5-3e93-4337-96e2-162d5181d36b/download/2025-2026-sdn-conflict-related-incidents-affecting-water-systems-incident-data.xlsx |
| insecurity_insight_sdn | 20261215T050304Z | 2024-2026-sdn-conflict-related-incidents-affecting-food-systems-incident-data.xlsx | 29211 | 6ace592a2ba1fad3… | https://data.humdata.org/dataset/681c1690-6c99-4c66-842c-0ab99a731af4/resource/f210b897-3f11-4996-a5c5-f924fc40cd32/download/2024-2026-sdn-conflict-related-incidents-affecting-food-systems-incident-data.xlsx |
| heigit_health_access_sdn | 20261215T050358Z | SDN_hospitals_access_wide.csv | 311201 | 2905343e0f243d57… | https://hot.storage.heigit.org/heigit-hdx-public/access/sdn/SDN_hospitals_access_wide.csv |
| heigit_health_access_sdn | 20261215T050358Z | SDN_primary_healthcare_access_wide.csv | 229759 | d8430dd96fc96813… | https://hot.storage.heigit.org/heigit-hdx-public/access/sdn/SDN_primary_healthcare_access_wide.csv |
| ocha_3w_sdn | 20261215T050826Z | 2024-consolidated-3w-data-jan-to-dec.xlsx | 307408 | b07f9e6e7ccbe769… | https://data.humdata.org/dataset/bdccda24-2122-416c-aed1-6bdebcfea76c/resource/02924c81-0b6d-406f-a0f1-2c9cf591294b/download/2024-consolidated-3w-data-jan-to-dec.xlsx |
| ocha_3w_sdn | 20261215T050826Z | 2025-consolidated-3w-data-january-to-december.xlsx | 559719 | 6b3a2d8b3ccf1469… | https://data.humdata.org/dataset/bdccda24-2122-416c-aed1-6bdebcfea76c/resource/13bd8a3b-3748-4f48-9bea-5b376c08fab5/download/2025-consolidated-3w-data-january-to-december.xlsx |
| ocha_3w_sdn | 20261215T050826Z | 2026-consolidated-3w-data-january-to-july.xlsx | 339441 | d1778afd1d39acca… | https://data.humdata.org/dataset/bdccda24-2122-416c-aed1-6bdebcfea76c/resource/2db829b4-19e4-436f-80c6-f3ebe39d2766/download/2026-consolidated-3w-data-january-to-july.xlsx |
| hapi_funding_sdn | 20261215T050425Z | hdx_hapi_funding_sdn.csv | 6573 | 22db17c71d0d46f2… | https://data.humdata.org/dataset/8c08e457-c0c7-404b-ab5a-201539a7fbc1/resource/d74f57dd-2a9a-469c-b05a-d6595698b205/download/hdx_hapi_funding_sdn.csv |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2020_CN_1km_R2025A_UA_v1.tif | 3028856 | 8d26d65b55034535… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/SDN/v1/1km_ua/constrained/sdn_pop_2020_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2021_CN_1km_R2025A_UA_v1.tif | 3032955 | 6a04d73862bcec4b… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2021/SDN/v1/1km_ua/constrained/sdn_pop_2021_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2022_CN_1km_R2025A_UA_v1.tif | 3035124 | 8cd85719288ed8c2… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2022/SDN/v1/1km_ua/constrained/sdn_pop_2022_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2023_CN_1km_R2025A_UA_v1.tif | 3039416 | 063ddc9dcd0e09cc… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2023/SDN/v1/1km_ua/constrained/sdn_pop_2023_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2024_CN_1km_R2025A_UA_v1.tif | 3060245 | a8eac5bfc09963e8… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2024/SDN/v1/1km_ua/constrained/sdn_pop_2024_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2025_CN_1km_R2025A_UA_v1.tif | 3062186 | ea804516c006fb03… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/SDN/v1/1km_ua/constrained/sdn_pop_2025_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2026_CN_1km_R2025A_UA_v1.tif | 3065470 | fe9e65432175bc15… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2026/SDN/v1/1km_ua/constrained/sdn_pop_2026_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2027_CN_1km_R2025A_UA_v1.tif | 3067508 | a8e520122b8b30ef… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2027/SDN/v1/1km_ua/constrained/sdn_pop_2027_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2028_CN_1km_R2025A_UA_v1.tif | 3070393 | 8e6493124c584e33… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2028/SDN/v1/1km_ua/constrained/sdn_pop_2028_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2029_CN_1km_R2025A_UA_v1.tif | 3070062 | 20a16f765d8d5454… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2029/SDN/v1/1km_ua/constrained/sdn_pop_2029_CN_1km_R2025A_UA_v1.tif |
| worldpop_sdn | 20261215T050438Z | sdn_pop_2030_CN_1km_R2025A_UA_v1.tif | 3072516 | 689d986ba5b3b02b… | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2030/SDN/v1/1km_ua/constrained/sdn_pop_2030_CN_1km_R2025A_UA_v1.tif |
| faostat_qcl_sdn | 20261204T054202Z | sdn_faostat_crops_livestock_products.csv | 1825415 | 99bca23369f35411… | https://data.humdata.org/dataset/3a754c3b-3ba7-4010-9b6f-89ae71f80a65/resource/e6927577-f24a-4316-9845-531aacc9f8e9/download/sdn_faostat_crops_livestock_products.csv |
| faostat_fs_sdn | 20261204T054210Z | sdn_faostat_food_security_indicators.csv | 147767 | 6bade54e738897a5… | https://data.humdata.org/dataset/36e202a0-fb14-40b4-807a-bb8e896e31d3/resource/ed2bb870-a8d0-4516-b805-9c4766556462/download/sdn_faostat_food_security_indicators.csv |
| faostat_bulk_qcl | 20261204T054551Z | Production_Crops_Livestock_E_Africa.zip | 4319333 | 4d8e2e50fbae5458… | https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_Africa.zip |
| asap_cropland_sdn | 20261205T050946Z | asap_l2_fpar_z_crop.csv | 12845239 | 1cb5be7d597822eb… | https://agricultural-production-hotspots.ec.europa.eu/export/rum/export.php |
| asap_cropland_sdn | 20261205T050946Z | asap_l2_fparc_z_crop_season.csv | 13447199 | eead46da9e4526c2… | https://agricultural-production-hotspots.ec.europa.eu/export/rum/export.php |
| asap_cropland_sdn | 20261205T050946Z | asap_l2_fpar_z_rangeland.csv | 14154079 | 27ce55078f76f3f0… | https://agricultural-production-hotspots.ec.europa.eu/export/rum/export.php |
| asap_cropland_sdn | 20261205T050946Z | asap_l2_spi3_crop.csv | 17043507 | d8b707ccd68c0a2c… | https://agricultural-production-hotspots.ec.europa.eu/export/rum/export.php |
| asap_cropland_sdn | 20261205T050946Z | asap_l2_rain_crop.csv | 18072493 | a66d92285ae11a3a… | https://agricultural-production-hotspots.ec.europa.eu/export/rum/export.php |
| asap_cropland_sdn | 20261205T050946Z | asap_l2_wsi_z_crop_season.csv | 21316406 | 9eb667b9dd0f40db… | https://agricultural-production-hotspots.ec.europa.eu/export/rum/export.php |
| asap_cropland_sdn | 20261205T050946Z | gaul2_asap_v06.zip | 44177912 | dfa6e626c4900f1d… | https://agricultural-production-hotspots.ec.europa.eu/files/gaul2_asap_v06.zip |
| fewsnet_crop_production_sdn | 20261205T053742Z | fewsnet_crop_production_sd.csv | 19452434 | 2b44b3c7df1cebe7… | https://fdw.fews.net/api/cropproductionindicatorvalue/ |
| unicef_gam_caseload_sdn | 20261205T053746Z | sdn-2025-u5-gam.xlsx | 30309 | 92db7bcbd2d42633… | https://data.humdata.org/dataset/fd46faee-8859-4268-a7e5-8f40ea815f96/resource/1ddc5781-87a5-4241-b78b-06e1052a2a3f/download/sdn-2025-u5-gam.xlsx |
| unicef_gam_caseload_sdn | 20261205T053746Z | sdn-2022-u5-gam.xlsx | 30516 | 38fd917e24ea1ea5… | https://data.humdata.org/dataset/fd46faee-8859-4268-a7e5-8f40ea815f96/resource/505faef6-df32-415b-bb87-18504e82950e/download/sdn-2022-u5-gam.xlsx |
| s3m_ii_sdn_2018 | 20261205T053753Z | s3m-ii-results_v1.xlsx | 1199708 | 9621b12bce967383… | https://data.humdata.org/dataset/4638b2c6-1b60-4efd-a2c0-38b9501fea9e/resource/4e517fd7-ead5-4538-ae56-cd2078d37606/download/s3m-ii-results_v1.xlsx |
| wb_wdi_sdn | 20261205T053757Z | wdi_FP.CPI.TOTL.ZG.json | 14900 | f9db407b4128aaf4… | https://api.worldbank.org/v2/country/SDN/indicator/FP.CPI.TOTL.ZG |
| wb_wdi_sdn | 20261205T053757Z | wdi_PA.NUS.FCRF.json | 15565 | 8a8e4cfe51c6f8b6… | https://api.worldbank.org/v2/country/SDN/indicator/PA.NUS.FCRF |
| wb_wdi_sdn | 20261205T053757Z | wdi_SP.POP.TOTL.json | 12890 | bb04f7bd742b53a8… | https://api.worldbank.org/v2/country/SDN/indicator/SP.POP.TOTL |
| wb_wdi_sdn | 20261205T053757Z | wdi_NY.GDP.PCAP.CD.json | 14328 | 87f101bc2f14b8bb… | https://api.worldbank.org/v2/country/SDN/indicator/NY.GDP.PCAP.CD |
| wb_wdi_sdn | 20261205T053757Z | wdi_SI.POV.DDAY.json | 15932 | cc67e2586af6d43c… | https://api.worldbank.org/v2/country/SDN/indicator/SI.POV.DDAY |
| wb_wdi_sdn | 20261205T053757Z | wdi_SN.ITK.DEFC.ZS.json | 14872 | a16bbde8ea96482a… | https://api.worldbank.org/v2/country/SDN/indicator/SN.ITK.DEFC.ZS |
| wb_wdi_sdn | 20261205T053757Z | wdi_AG.PRD.CREL.MT.json | 13964 | eaa87112cc2ccdbe… | https://api.worldbank.org/v2/country/SDN/indicator/AG.PRD.CREL.MT |
| wb_wdi_sdn | 20261205T053757Z | wdi_AG.YLD.CREL.KG.json | 13672 | b0c8ed7784cc02f7… | https://api.worldbank.org/v2/country/SDN/indicator/AG.YLD.CREL.KG |
| wb_wdi_sdn | 20261205T053757Z | wdi_SH.STA.WAST.ZS.json | 15932 | 555423c05d2419ab… | https://api.worldbank.org/v2/country/SDN/indicator/SH.STA.WAST.ZS |
| wb_wdi_sdn | 20261205T053757Z | wdi_SH.STA.STNT.ZS.json | 15800 | f6e7d5f1b0420ead… | https://api.worldbank.org/v2/country/SDN/indicator/SH.STA.STNT.ZS |
| wb_wdi_sdn | 20261205T053757Z | wdi_SH.DYN.MORT.json | 14634 | d5744d9da5ef82ad… | https://api.worldbank.org/v2/country/SDN/indicator/SH.DYN.MORT |
| wb_wdi_sdn | 20261205T053757Z | wdi_SP.DYN.IMRT.IN.json | 14734 | 5fa8367a915de828… | https://api.worldbank.org/v2/country/SDN/indicator/SP.DYN.IMRT.IN |
| wb_wdi_sdn | 20261205T053757Z | wdi_SP.DYN.CDRT.IN.json | 14187 | fa757ffa9d08eec6… | https://api.worldbank.org/v2/country/SDN/indicator/SP.DYN.CDRT.IN |
| wb_wdi_sdn | 20261205T053757Z | wdi_TM.VAL.FOOD.ZS.UN.json | 15025 | 75ca9721d4d65cf0… | https://api.worldbank.org/v2/country/SDN/indicator/TM.VAL.FOOD.ZS.UN |

## Observations by nature and missingness

| dataset_id | data_nature | missingness_status | n |
|---|---|---|---|
| asap_cropland_sdn | derived | observed | 378 |
| asap_cropland_sdn | satellite_estimate | observed | 365951 |
| asap_cropland_sdn | satellite_estimate | partial_period | 18903 |
| cod_ps_sdn | estimate | observed | 414 |
| faostat_bulk_qcl | observed | observed | 3467 |
| faostat_fs_sdn | estimate | missing_in_source | 390 |
| faostat_fs_sdn | estimate | observed | 473 |
| faostat_qcl_sdn | observed | missing_in_source | 435 |
| faostat_qcl_sdn | observed | observed | 13324 |
| fewsnet_crop_production_sdn | estimate | missing_in_source | 4651 |
| fewsnet_crop_production_sdn | estimate | not_collected | 809 |
| fewsnet_crop_production_sdn | estimate | observed | 12996 |
| fewsnet_ipc_sdn | ipc_compatible_assessment | observed | 8377 |
| fewsnet_ipc_sdn | ipc_compatible_projection | observed | 780 |
| hapi_conflict_events | observed | missing_in_source | 67851 |
| hapi_conflict_events | observed | observed | 339255 |
| hapi_funding_sdn | observed | observed | 81 |
| hapi_humanitarian_needs | planning_figure | observed | 9114 |
| hapi_national_risk | derived | observed | 5 |
| hapi_poverty | estimate | observed | 100 |
| hapi_refugees | observed | observed | 132 |
| heigit_health_access_sdn | derived | observed | 861 |
| insecurity_insight_sdn | observed | observed | 2097 |
| iom_dtm_sdn | estimate | observed | 68169 |
| ipc_sdn | derived | missing_in_source | 338 |
| ipc_sdn | derived | observed | 3931 |
| ipc_sdn | official_assessment | not_analysed | 131 |
| ipc_sdn | official_assessment | observed | 16250 |
| ipc_sdn | official_projection | not_analysed | 4269 |
| ipc_sdn | official_projection | observed | 35204 |
| ocha_3w_sdn | observed | observed | 29295 |
| s3m_ii_sdn_2018 | observed | observed | 1632 |
| sudan_shahid_verified | observed | observed | 909 |
| unicef_gam_caseload_sdn | planning_figure | observed | 1131 |
| wb_wdi_sdn | observed | observed | 644 |
| wfp_food_prices_sdn | observed | observed | 47299 |
| wfp_ndvi_sdn | derived | observed | 106872 |
| wfp_ndvi_sdn | derived | partial_period | 366 |
| wfp_ndvi_sdn | satellite_estimate | observed | 53436 |
| wfp_ndvi_sdn | satellite_estimate | partial_period | 183 |
| wfp_rainfall_sdn | derived | observed | 201300 |
| wfp_rainfall_sdn | satellite_estimate | observed | 402600 |
| worldpop_sdn | estimate | observed | 2299 |

