# Model registry and validation metrics (generated 2026-12-15T05:40:54+00:00)

## Registered models

| model_id | version | family | status | research_grade | n_train | training_period | validation_strategy |
|---|---|---|---|---|---|---|---|
| model_b_bayes_phase3plus | 1.1.0 | bayesian_hierarchical | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round |
| model_b_bayes_phase4plus | 1.1.0 | bayesian_hierarchical | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round |
| benchmark_ipc_projection | 1.0.0 | benchmark | benchmark | reference | 0 | n/a | same folds |
| model_f_displacement | 1.0.0 | descriptive_index | analysis | experimental | 189 | latest | Spearman(log1p idp_share, Δ Phase3+) = -0.015 (p=0.722, n=568) |
| model_i_access_watch | 1.0.0 | descriptive_index | analysis | experimental | 189 | latest | Spearman(flag count at issue month, Δ Phase 3+ share at next IPC analysis) = 0.053 (p=0.149, n=733, rounds=5) |
| model_d_env_stress | 1.1.0 | environmental_index | analysis | experimental | 11856 | 2015–present | lag correlation with subsequent IPC change (bootstrap CI) |
| model_a_cls_baseline_persistence | 1.0.0 | food_security_classification | baseline | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_a_cls_lightgbm_classifier | 1.0.0 | food_security_classification | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_a_cls_logistic_full | 1.0.0 | food_security_classification | primary | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_a_baseline_persistence | 1.0.0 | food_security_forecast | primary | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_baseline_state_climatology | 1.0.0 | food_security_forecast | baseline | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_lightgbm_full | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_lightgbm_plus_health | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_full | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_ipc_only | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_no_spatial | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_plus_health | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ordinal_logit | 1.0.0 | food_security_ordinal | primary | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_c_spatial | 1.0.0 | spatial_analysis | analysis | experimental | 1020 | 2021-04 – 2026-02 | permutation inference |
| model_e_price_millet | 1.1.0 | time_series | primary | experimental | 121 | 2016-11 – 2026-11 | rolling origin, 24 origins, horizons 1–6 |
| model_e_price_sorghum | 1.1.0 | time_series | primary | experimental | 121 | 2016-11 – 2026-11 | rolling origin, 24 origins, horizons 1–6 |
| model_e_price_wheat_flour | 1.1.0 | time_series | primary | experimental | 77 | 2020-07 – 2026-11 | rolling origin, 24 origins, horizons 1–6 |

## Model A cross-validation summary

| model | split_strategy | n | folds | mae | rmse | bias | cls_recall | cls_precision | cls_false_negative_rate | interval_coverage | interval_width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ridge_logit_plus_health | leave_one_state_out | 832 | 18 | 0.0859 | 0.1064 | -0.0078 | 0.9890 | 0.8480 | 0.0110 |  |  |
| ridge_logit_full | leave_one_state_out | 832 | 18 | 0.0881 | 0.1100 | -0.0071 | 0.9895 | 0.8376 | 0.0105 |  |  |
| lightgbm_full | leave_one_state_out | 832 | 18 | 0.0891 | 0.1098 | 0.0028 | 0.9843 | 0.8680 | 0.0157 |  |  |
| lightgbm_plus_health | leave_one_state_out | 832 | 18 | 0.0903 | 0.1099 | 0.0011 | 0.9763 | 0.8675 | 0.0237 |  |  |
| ridge_logit_no_spatial | leave_one_state_out | 832 | 18 | 0.0904 | 0.1130 | -0.0086 | 0.9858 | 0.8403 | 0.0142 |  |  |
| ridge_logit_ipc_only | leave_one_state_out | 832 | 18 | 0.0911 | 0.1137 | -0.0096 | 0.9955 | 0.8397 | 0.0045 |  |  |
| baseline_persistence | leave_one_state_out | 832 | 18 | 0.1023 | 0.1323 | -0.0542 | 0.7660 | 0.9402 | 0.2340 |  |  |
| baseline_state_climatology | leave_one_state_out | 832 | 18 | 0.1323 | 0.1551 | -0.0011 | 1.0000 | 0.8329 | 0.0000 |  |  |
| benchmark_ipc_projection | rolling_origin | 183 | 1 | 0.0237 | 0.0496 | 0.0018 |  |  |  |  |  |
| baseline_persistence | rolling_origin | 471 | 3 | 0.0946 | 0.1221 | -0.0269 | 0.9377 | 0.9647 | 0.0623 | 0.8533 | 0.3588 |
| ridge_logit_ipc_only | rolling_origin | 471 | 3 | 0.0963 | 0.1185 | 0.0116 | 1.0000 | 0.9405 | 0.0000 | 0.8187 | 0.3274 |
| lightgbm_plus_health | rolling_origin | 471 | 3 | 0.1114 | 0.1366 | -0.0024 | 1.0000 | 0.9405 | 0.0000 | 0.9200 | 0.4321 |
| lightgbm_full | rolling_origin | 471 | 3 | 0.1135 | 0.1394 | -0.0162 | 0.9978 | 0.9425 | 0.0022 | 0.9093 | 0.4312 |
| ridge_logit_plus_health | rolling_origin | 471 | 3 | 0.1253 | 0.1531 | 0.0613 | 0.9867 | 0.9400 | 0.0133 | 0.6613 | 0.3201 |
| ridge_logit_full | rolling_origin | 471 | 3 | 0.1287 | 0.1562 | 0.0442 | 0.9578 | 0.9457 | 0.0422 | 0.6853 | 0.3452 |
| ridge_logit_no_spatial | rolling_origin | 471 | 3 | 0.1327 | 0.1591 | 0.0170 | 0.9444 | 0.9475 | 0.0556 | 0.8027 | 0.4091 |
| baseline_state_climatology | rolling_origin | 471 | 3 | 0.1354 | 0.1647 | -0.1046 | 0.9506 | 0.9509 | 0.0494 | 0.8213 | 0.4920 |
| baseline_persistence | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0548 | 0.0730 | 0.0384 |  |  |  |  |  |
| ridge_logit_ipc_only | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0824 | 0.0957 | 0.0733 |  |  |  |  |  |
| lightgbm_full | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0949 | 0.1176 | 0.0543 |  |  |  |  |  |
| lightgbm_plus_health | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0950 | 0.1162 | 0.0717 |  |  |  |  |  |
| baseline_state_climatology | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1029 | 0.1268 | -0.0535 |  |  |  |  |  |
| ridge_logit_no_spatial | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1450 | 0.1646 | 0.1355 |  |  |  |  |  |
| ridge_logit_plus_health | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1529 | 0.1780 | 0.1483 |  |  |  |  |  |
| ridge_logit_full | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1586 | 0.1816 | 0.1541 |  |  |  |  |  |

## Model B vs persistence (same rows, rolling origin; threshold: share ≥ 20%, decision at p ≥ 0.5)

| target | metric | bayes | persistence |
|---|---|---|---|
| phase3plus_share | bias | 0.0615 | -0.0269 |
| phase3plus_share | mae | 0.1187 | 0.0946 |
| phase3plus_share | thr_brier | 0.0467 | 0.0866 |
| phase3plus_share | thr_false_negative_rate | 0.0090 | 0.0623 |
| phase3plus_share | thr_precision | 0.9464 | 0.9647 |
| phase3plus_share | thr_recall | 0.9910 | 0.9377 |
| phase3plus_share | thr_roc_auc | 0.9107 | 0.7035 |
| phase4plus_share | bias | 0.0316 | -0.0025 |
| phase4plus_share | mae | 0.0699 | 0.0593 |
| phase4plus_share | thr_brier | 0.1584 | 0.1917 |
| phase4plus_share | thr_false_negative_rate | 0.3269 | 0.4861 |
| phase4plus_share | thr_precision | 0.4931 | 0.6052 |
| phase4plus_share | thr_recall | 0.6731 | 0.5139 |
| phase4plus_share | thr_roc_auc | 0.8215 | 0.7025 |

## Model B MCMC diagnostics

| model_id | chains | draws | max_abs_geweke_z | max_split_rhat | min_ess_beta | sigma_mean | tau_locality_mean | tau_round_mean | tau_spatial_mean | tau_state_mean |
|---|---|---|---|---|---|---|---|---|---|---|
| model_b_bayes_phase3plus | 4 | 4000 | 3.2445 | 1.0096 | 521.4230 | 0.2555 | 0.1683 | 0.4556 | 0.6078 | 0.2794 |
| model_b_bayes_phase4plus | 4 | 4000 | 2.8793 | 1.0063 | 667.3546 | 0.4290 | 0.1766 | 0.4601 | 0.7910 | 0.2983 |

## Model B prior sensitivity

| variant | mean_predicted_share | mean_p_ge_20pct | n_localities_p_ge_20pct_over_0.8 | mean_ci90_width |
|---|---|---|---|---|
| baseline (β sd 1, IG(2,0.5)) | 0.5061 | 0.9095 | 155 | 0.4978 |
| tight β (sd 0.25) | 0.5057 | 0.9094 | 155 | 0.4982 |
| wide β (sd 4) | 0.5061 | 0.9095 | 155 | 0.4978 |
| diffuse variances IG(1,0.1) | 0.5059 | 0.9221 | 158 | 0.4539 |
| informative variances IG(5,2) | 0.5017 | 0.8861 | 146 | 0.5571 |
| drift prior tight (sd 0.1, ≈ persistence) | 0.4706 | 0.8820 | 147 | 0.4864 |
| drift prior wide (sd 5) | 0.5081 | 0.9108 | 155 | 0.4990 |
| no spatial gradient covariate | 0.5079 | 0.8904 | 149 | 0.5191 |
| spatial gradient covariate only | 0.4800 | 0.8924 | 149 | 0.4971 |
| no spatial round shock (v1.0 structure) | 0.4980 | 0.8962 | 151 | 0.4905 |

## Model C Moran's I

| round | quantity | I | p_value |
|---|---|---|---|
| 2021-04 | change_vs_previous_round |  |  |
| 2021-04 | phase3plus_share | 0.3525 | 0.0010 |
| 2022-04 | change_vs_previous_round | 0.1276 | 0.0040 |
| 2022-04 | phase3plus_share | 0.4074 | 0.0010 |
| 2023-06 | change_vs_previous_round | 0.4621 | 0.0010 |
| 2023-06 | phase3plus_share | 0.5877 | 0.0010 |
| 2024-04 | change_vs_previous_round | 0.3208 | 0.0010 |
| 2024-04 | phase3plus_share | 0.6590 | 0.0010 |
| 2024-04 | residual_bayes_b | 0.5366 | 0.0010 |
| 2024-04 | residual_persistence | 0.3208 | 0.0010 |
| 2025-09 | change_vs_previous_round | 0.3877 | 0.0010 |
| 2025-09 | phase3plus_share | 0.6232 | 0.0010 |
| 2025-09 | residual_bayes_b | 0.4443 | 0.0010 |
| 2025-09 | residual_persistence | 0.3877 | 0.0010 |
| 2026-02 | change_vs_previous_round | 0.1601 | 0.0010 |
| 2026-02 | phase3plus_share | 0.6406 | 0.0010 |
| 2026-02 | residual_bayes_b | 0.1315 | 0.0070 |
| 2026-02 | residual_persistence | 0.1601 | 0.0010 |

## Model C local Moran's I (LISA): significant localities per round

| round | quantity | tests | p_lt_005 | fdr_significant | high_high | low_low |
|---|---|---|---|---|---|---|
| 2021-04 | phase3plus_share | 186 | 43 | 6 | 13 | 24 |
| 2022-04 | change_vs_previous_round | 186 | 34 | 0 | 7 | 12 |
| 2022-04 | phase3plus_share | 186 | 57 | 13 | 27 | 26 |
| 2023-06 | change_vs_previous_round | 174 | 54 | 7 | 24 | 25 |
| 2023-06 | phase3plus_share | 175 | 69 | 25 | 32 | 35 |
| 2024-04 | change_vs_previous_round | 93 | 22 | 8 | 10 | 9 |
| 2024-04 | phase3plus_share | 94 | 26 | 4 | 10 | 16 |
| 2025-09 | change_vs_previous_round | 188 | 49 | 8 | 21 | 23 |
| 2025-09 | phase3plus_share | 188 | 74 | 47 | 29 | 38 |
| 2026-02 | change_vs_previous_round | 187 | 28 | 0 | 9 | 13 |
| 2026-02 | phase3plus_share | 187 | 79 | 48 | 36 | 39 |

## Model D lag correlations

| variable | mask | lag_months | target | spearman_rho | ci95_low | ci95_high | p_value | n |
|---|---|---|---|---|---|---|---|---|
| rain_3m_pct | all land | 1 | Δ Phase 3+ share | -0.0002 | -0.0817 | 0.0736 | 0.9962 | 736 |
| rain_3m_pct | all land | 3 | Δ Phase 3+ share | -0.0533 | -0.1309 | 0.0177 | 0.1483 | 736 |
| rain_3m_pct | all land | 6 | Δ Phase 3+ share | -0.1065 | -0.1716 | -0.0333 | 0.0038 | 736 |
| rain_3m_pct | all land | 9 | Δ Phase 3+ share | 0.2553 | 0.1823 | 0.3237 | 0.0000 | 736 |
| rain_3m_pct | all land | 12 | Δ Phase 3+ share | 0.0262 | -0.0473 | 0.0961 | 0.4774 | 736 |
| rain_season_pct | all land | 1 | Δ Phase 3+ share | 0.0009 | -0.0678 | 0.0715 | 0.9807 | 736 |
| rain_season_pct | all land | 3 | Δ Phase 3+ share | 0.0135 | -0.0593 | 0.0957 | 0.7150 | 736 |
| rain_season_pct | all land | 6 | Δ Phase 3+ share | 0.0189 | -0.0549 | 0.0879 | 0.6093 | 736 |
| rain_season_pct | all land | 9 | Δ Phase 3+ share | -0.1614 | -0.2413 | -0.0833 | 0.0004 | 483 |
| rain_season_pct | all land | 12 | Δ Phase 3+ share | -0.1675 | -0.2352 | -0.0950 | 0.0000 | 736 |
| ndvi_pct | all land | 1 | Δ Phase 3+ share | 0.0221 | -0.0572 | 0.1009 | 0.5491 | 736 |
| ndvi_pct | all land | 3 | Δ Phase 3+ share | -0.1620 | -0.2313 | -0.0933 | 0.0000 | 736 |
| ndvi_pct | all land | 6 | Δ Phase 3+ share | -0.0158 | -0.0908 | 0.0564 | 0.6681 | 736 |
| ndvi_pct | all land | 9 | Δ Phase 3+ share | 0.0553 | -0.0142 | 0.1221 | 0.1340 | 736 |
| ndvi_pct | all land | 12 | Δ Phase 3+ share | -0.1932 | -0.2633 | -0.1154 | 0.0000 | 736 |
| ndvi_season_pct | all land | 1 | Δ Phase 3+ share | -0.0677 | -0.1417 | 0.0013 | 0.0663 | 736 |
| ndvi_season_pct | all land | 3 | Δ Phase 3+ share | -0.0542 | -0.1268 | 0.0136 | 0.1419 | 736 |
| ndvi_season_pct | all land | 6 | Δ Phase 3+ share | 0.0333 | -0.0457 | 0.1021 | 0.3677 | 736 |
| ndvi_season_pct | all land | 9 | Δ Phase 3+ share | -0.1350 | -0.2347 | -0.0415 | 0.0029 | 483 |
| ndvi_season_pct | all land | 12 | Δ Phase 3+ share | -0.1701 | -0.2413 | -0.0960 | 0.0000 | 736 |
| fpar_crop_z | cropland | 1 | Δ Phase 3+ share | 0.0489 | -0.0203 | 0.1218 | 0.1609 | 822 |
| fpar_crop_z | cropland | 3 | Δ Phase 3+ share | -0.0795 | -0.1460 | -0.0136 | 0.0227 | 822 |
| fpar_crop_z | cropland | 6 | Δ Phase 3+ share | 0.1197 | 0.0536 | 0.1841 | 0.0006 | 822 |
| fpar_crop_z | cropland | 9 | Δ Phase 3+ share | -0.0863 | -0.1500 | -0.0187 | 0.0133 | 822 |
| fpar_crop_z | cropland | 12 | Δ Phase 3+ share | -0.2043 | -0.2694 | -0.1383 | 0.0000 | 822 |
| fpar_crop_season_z | cropland | 1 | Δ Phase 3+ share | -0.1106 | -0.1742 | -0.0443 | 0.0015 | 822 |
| fpar_crop_season_z | cropland | 3 | Δ Phase 3+ share | -0.0406 | -0.1047 | 0.0220 | 0.2452 | 822 |
| fpar_crop_season_z | cropland | 6 | Δ Phase 3+ share | 0.0611 | -0.0057 | 0.1305 | 0.0798 | 822 |
| fpar_crop_season_z | cropland | 9 | Δ Phase 3+ share | -0.1082 | -0.2057 | -0.0255 | 0.0116 | 544 |
| fpar_crop_season_z | cropland | 12 | Δ Phase 3+ share | -0.1460 | -0.2151 | -0.0753 | 0.0000 | 822 |
| fparc_crop_season_z | cropland | 1 | Δ Phase 3+ share | -0.0490 | -0.1163 | 0.0096 | 0.1602 | 822 |
| fparc_crop_season_z | cropland | 3 | Δ Phase 3+ share | -0.1182 | -0.1796 | -0.0493 | 0.0007 | 822 |
| fparc_crop_season_z | cropland | 6 | Δ Phase 3+ share | 0.0365 | -0.0382 | 0.1086 | 0.2965 | 822 |
| fparc_crop_season_z | cropland | 9 | Δ Phase 3+ share | -0.0539 | -0.1202 | 0.0109 | 0.1227 | 822 |
| fparc_crop_season_z | cropland | 12 | Δ Phase 3+ share | -0.1057 | -0.1761 | -0.0432 | 0.0024 | 822 |
| spi3_crop | cropland | 1 | Δ Phase 3+ share | -0.2086 | -0.2830 | -0.1301 | 0.0000 | 674 |
| spi3_crop | cropland | 3 | Δ Phase 3+ share | 0.0630 | -0.0116 | 0.1314 | 0.0937 | 708 |
| spi3_crop | cropland | 6 | Δ Phase 3+ share | 0.3050 | 0.2353 | 0.3644 | 0.0000 | 721 |
| spi3_crop | cropland | 9 | Δ Phase 3+ share | 0.2002 | 0.1268 | 0.2656 | 0.0000 | 810 |
| spi3_crop | cropland | 12 | Δ Phase 3+ share | -0.0728 | -0.1484 | 0.0092 | 0.0683 | 628 |
| cereal_prod_anom | state production | 1 | Δ Phase 3+ share | 0.0475 | -0.0274 | 0.1174 | 0.1710 | 832 |
| cereal_prod_anom | state production | 3 | Δ Phase 3+ share | -0.0531 | -0.1208 | 0.0122 | 0.1262 | 832 |
| cereal_prod_anom | state production | 6 | Δ Phase 3+ share | -0.1152 | -0.1746 | -0.0506 | 0.0009 | 824 |
| cereal_prod_anom | state production | 9 | Δ Phase 3+ share | -0.1152 | -0.1809 | -0.0501 | 0.0009 | 824 |
| cereal_prod_anom | state production | 12 | Δ Phase 3+ share | -0.0227 | -0.0815 | 0.0398 | 0.5152 | 824 |

## Model E interval calibration (80%; sequential conformal vs model intervals, same rows)

| model_id | segment | interval_coverage_80 | interval_coverage_80_conformal | interval_coverage_80_model_same_rows | interval_width_80_conformal | interval_width_80_model_same_rows |
|---|---|---|---|---|---|---|
| model_e_price_millet | model=ets_damped | 0.5694 | 0.8889 | 0.5694 | 1.0679 | 0.4601 |
| model_e_price_millet | model=naive | 0.7500 | 0.8819 | 0.7500 | 0.8259 | 0.4622 |
| model_e_price_millet | model=sarima | 0.7014 | 0.9097 | 0.7014 | 0.8688 | 0.5747 |
| model_e_price_millet | model=seasonal_naive | 0.5625 | 0.7014 | 0.5625 | 1.4180 | 1.0285 |
| model_e_price_sorghum | model=ets_damped | 0.5069 | 0.8681 | 0.5069 | 1.2215 | 0.4870 |
| model_e_price_sorghum | model=naive | 0.6389 | 0.8194 | 0.6389 | 0.9291 | 0.4942 |
| model_e_price_sorghum | model=sarima | 0.6042 | 0.8194 | 0.6042 | 0.9686 | 0.6246 |
| model_e_price_sorghum | model=seasonal_naive | 0.5417 | 0.6389 | 0.5417 | 1.5883 | 1.0871 |
| model_e_price_wheat_flour | model=ets_damped | 0.8542 | 0.8182 | 0.8531 | 0.7282 | 0.5615 |
| model_e_price_wheat_flour | model=naive | 0.8681 | 0.8322 | 0.8671 | 0.6592 | 0.5782 |
| model_e_price_wheat_flour | model=sarima | 0.8264 | 0.8601 | 0.8252 | 0.7025 | 0.6945 |
| model_e_price_wheat_flour | model=seasonal_naive | 0.6458 | 0.6294 | 0.6503 | 0.6251 | 0.9376 |

## Model E reporting gaps and selection bias

| commodity | n_gaps | n_markets_with_gaps | n_open_gaps | n_gaps_with_conflict_data | mean_log_conflict_ratio_gap_vs_reporting | ci95_conflict | share_gaps_more_conflict_than_when_reporting | n_closed_gaps | mean_reentry_excess_log_change | ci95_reentry | composition_effect_log_latest | composition_effect_log_max_abs_since_2023_04 | yoy_median_latest | yoy_matched_latest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sorghum | 38 | 15 | 4 | 38 | 0.2204 | [0.0428, 0.4189] | 0.5526 | 34 | 0.0352 | [-0.094, 0.1631] | 0.1175 | 0.4261 | 6.9954 | 5.2812 |
| Millet | 45 | 17 | 4 | 45 | 0.1669 | [-0.0132, 0.3529] | 0.5556 | 41 | 0.0588 | [-0.055, 0.1817] | 0.0450 | 0.3227 | 5.2268 | 4.4177 |
| Wheat flour | 60 | 19 | 4 | 60 | 0.0816 | [-0.1053, 0.2762] | 0.5333 | 56 | -0.0285 | [-0.1873, 0.0976] | -0.0883 | 0.5490 | 2.8667 | 2.1654 |

## All pooled evaluation metrics

| model_id | split_strategy | segment | metric | value | n |
|---|---|---|---|---|---|
| benchmark_ipc_projection | rolling_origin | all | bias | 0.0018 | 183.0000 |
| benchmark_ipc_projection | rolling_origin | all | mae | 0.0237 | 183.0000 |
| benchmark_ipc_projection | rolling_origin | all | rmse | 0.0496 | 183.0000 |
| model_a_baseline_persistence | leave_one_state_out | all | bias | -0.0542 | 832.0000 |
| model_a_baseline_persistence | leave_one_state_out | all | cls_false_negative_rate | 0.2340 | 832.0000 |
| model_a_baseline_persistence | leave_one_state_out | all | cls_precision | 0.9402 | 832.0000 |
| model_a_baseline_persistence | leave_one_state_out | all | cls_recall | 0.7660 | 832.0000 |
| model_a_baseline_persistence | leave_one_state_out | all | mae | 0.1023 | 832.0000 |
| model_a_baseline_persistence | leave_one_state_out | all | rmse | 0.1323 | 832.0000 |
| model_a_baseline_persistence | rolling_origin | all | bias | -0.0269 | 471.0000 |
| model_a_baseline_persistence | rolling_origin | all | cls_false_negative_rate | 0.0623 | 471.0000 |
| model_a_baseline_persistence | rolling_origin | all | cls_precision | 0.9647 | 471.0000 |
| model_a_baseline_persistence | rolling_origin | all | cls_recall | 0.9377 | 471.0000 |
| model_a_baseline_persistence | rolling_origin | all | interval_coverage | 0.8533 | 375.0000 |
| model_a_baseline_persistence | rolling_origin | all | interval_width | 0.3588 | 375.0000 |
| model_a_baseline_persistence | rolling_origin | all | mae | 0.0946 | 471.0000 |
| model_a_baseline_persistence | rolling_origin | all | rmse | 0.1221 | 471.0000 |
| model_a_baseline_persistence | rolling_origin_ipc_projection_subset | all | bias | 0.0384 | 183.0000 |
| model_a_baseline_persistence | rolling_origin_ipc_projection_subset | all | mae | 0.0548 | 183.0000 |
| model_a_baseline_persistence | rolling_origin_ipc_projection_subset | all | rmse | 0.0730 | 183.0000 |
| model_a_baseline_state_climatology | leave_one_state_out | all | bias | -0.0011 | 832.0000 |
| model_a_baseline_state_climatology | leave_one_state_out | all | cls_false_negative_rate | 0.0000 | 832.0000 |
| model_a_baseline_state_climatology | leave_one_state_out | all | cls_precision | 0.8329 | 832.0000 |
| model_a_baseline_state_climatology | leave_one_state_out | all | cls_recall | 1.0000 | 832.0000 |
| model_a_baseline_state_climatology | leave_one_state_out | all | mae | 0.1323 | 832.0000 |
| model_a_baseline_state_climatology | leave_one_state_out | all | rmse | 0.1551 | 832.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | bias | -0.1046 | 471.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | cls_false_negative_rate | 0.0494 | 471.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | cls_precision | 0.9509 | 471.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | cls_recall | 0.9506 | 471.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | interval_coverage | 0.8213 | 375.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | interval_width | 0.4920 | 375.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | mae | 0.1354 | 471.0000 |
| model_a_baseline_state_climatology | rolling_origin | all | rmse | 0.1647 | 471.0000 |
| model_a_baseline_state_climatology | rolling_origin_ipc_projection_subset | all | bias | -0.0535 | 183.0000 |
| model_a_baseline_state_climatology | rolling_origin_ipc_projection_subset | all | mae | 0.1029 | 183.0000 |
| model_a_baseline_state_climatology | rolling_origin_ipc_projection_subset | all | rmse | 0.1268 | 183.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | brier | 0.0866 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | f1 | 0.9482 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | false_negative_rate | 0.0623 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | log_loss | 0.3264 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | pr_auc | 0.9623 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | precision | 0.9647 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | prevalence | 0.9384 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | recall | 0.9377 | 471.0000 |
| model_a_cls_baseline_persistence | rolling_origin | all | roc_auc | 0.7035 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | brier | 0.0591 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | f1 | 0.9643 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | false_negative_rate | 0.0134 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | log_loss | 0.2387 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | pr_auc | 0.9848 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | precision | 0.9444 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | prevalence | 0.9384 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | recall | 0.9866 | 471.0000 |
| model_a_cls_lightgbm_classifier | rolling_origin | all | roc_auc | 0.8166 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | brier | 0.0584 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | f1 | 0.9588 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | false_negative_rate | 0.0222 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | log_loss | 0.2004 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | pr_auc | 0.9939 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | precision | 0.9418 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | prevalence | 0.9384 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | recall | 0.9778 | 471.0000 |
| model_a_cls_logistic_full | rolling_origin | all | roc_auc | 0.8892 | 471.0000 |
| model_a_lightgbm_full | leave_one_state_out | all | bias | 0.0028 | 832.0000 |
| model_a_lightgbm_full | leave_one_state_out | all | cls_false_negative_rate | 0.0157 | 832.0000 |
| model_a_lightgbm_full | leave_one_state_out | all | cls_precision | 0.8680 | 832.0000 |
| model_a_lightgbm_full | leave_one_state_out | all | cls_recall | 0.9843 | 832.0000 |
| model_a_lightgbm_full | leave_one_state_out | all | mae | 0.0891 | 832.0000 |
| model_a_lightgbm_full | leave_one_state_out | all | rmse | 0.1098 | 832.0000 |
| model_a_lightgbm_full | rolling_origin | all | bias | -0.0162 | 471.0000 |
| model_a_lightgbm_full | rolling_origin | all | cls_false_negative_rate | 0.0022 | 471.0000 |
| model_a_lightgbm_full | rolling_origin | all | cls_precision | 0.9425 | 471.0000 |
| model_a_lightgbm_full | rolling_origin | all | cls_recall | 0.9978 | 471.0000 |
| model_a_lightgbm_full | rolling_origin | all | interval_coverage | 0.9093 | 375.0000 |
| model_a_lightgbm_full | rolling_origin | all | interval_width | 0.4312 | 375.0000 |
| model_a_lightgbm_full | rolling_origin | all | mae | 0.1135 | 471.0000 |
| model_a_lightgbm_full | rolling_origin | all | rmse | 0.1394 | 471.0000 |
| model_a_lightgbm_full | rolling_origin_ipc_projection_subset | all | bias | 0.0543 | 183.0000 |
| model_a_lightgbm_full | rolling_origin_ipc_projection_subset | all | mae | 0.0949 | 183.0000 |
| model_a_lightgbm_full | rolling_origin_ipc_projection_subset | all | rmse | 0.1176 | 183.0000 |
| model_a_lightgbm_plus_health | leave_one_state_out | all | bias | 0.0011 | 832.0000 |
| model_a_lightgbm_plus_health | leave_one_state_out | all | cls_false_negative_rate | 0.0237 | 832.0000 |
| model_a_lightgbm_plus_health | leave_one_state_out | all | cls_precision | 0.8675 | 832.0000 |
| model_a_lightgbm_plus_health | leave_one_state_out | all | cls_recall | 0.9763 | 832.0000 |
| model_a_lightgbm_plus_health | leave_one_state_out | all | mae | 0.0903 | 832.0000 |
| model_a_lightgbm_plus_health | leave_one_state_out | all | rmse | 0.1099 | 832.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | bias | -0.0024 | 471.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | cls_false_negative_rate | 0.0000 | 471.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | cls_precision | 0.9405 | 471.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | cls_recall | 1.0000 | 471.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | interval_coverage | 0.9200 | 375.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | interval_width | 0.4321 | 375.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | mae | 0.1114 | 471.0000 |
| model_a_lightgbm_plus_health | rolling_origin | all | rmse | 0.1366 | 471.0000 |
| model_a_lightgbm_plus_health | rolling_origin_ipc_projection_subset | all | bias | 0.0717 | 183.0000 |
| model_a_lightgbm_plus_health | rolling_origin_ipc_projection_subset | all | mae | 0.0950 | 183.0000 |
| model_a_lightgbm_plus_health | rolling_origin_ipc_projection_subset | all | rmse | 0.1162 | 183.0000 |
| model_a_ordinal_baseline_persistence | rolling_origin | all | accuracy | 0.6985 | 471.0000 |
| model_a_ordinal_baseline_persistence | rolling_origin | all | expected_phase_mae | 0.3036 | 471.0000 |
| model_a_ordinal_baseline_persistence | rolling_origin | all | ordinal_mae | 0.3036 | 471.0000 |
| model_a_ordinal_baseline_persistence | rolling_origin | all | overestimate_rate | 0.1168 | 471.0000 |
| model_a_ordinal_baseline_persistence | rolling_origin | all | rps | 0.0759 | 471.0000 |
| model_a_ordinal_baseline_persistence | rolling_origin | all | underestimate_rate | 0.1847 | 471.0000 |
| model_a_ordinal_logit | rolling_origin | all | accuracy | 0.6476 | 471.0000 |
| model_a_ordinal_logit | rolling_origin | all | expected_phase_mae | 0.3910 | 471.0000 |
| model_a_ordinal_logit | rolling_origin | all | ordinal_mae | 0.3524 | 471.0000 |
| model_a_ordinal_logit | rolling_origin | all | overestimate_rate | 0.2590 | 471.0000 |
| model_a_ordinal_logit | rolling_origin | all | rps | 0.0607 | 471.0000 |
| model_a_ordinal_logit | rolling_origin | all | underestimate_rate | 0.0934 | 471.0000 |
| model_a_ridge_logit_full | leave_one_state_out | all | bias | -0.0071 | 832.0000 |
| model_a_ridge_logit_full | leave_one_state_out | all | cls_false_negative_rate | 0.0105 | 832.0000 |
| model_a_ridge_logit_full | leave_one_state_out | all | cls_precision | 0.8376 | 832.0000 |
| model_a_ridge_logit_full | leave_one_state_out | all | cls_recall | 0.9895 | 832.0000 |
| model_a_ridge_logit_full | leave_one_state_out | all | mae | 0.0881 | 832.0000 |
| model_a_ridge_logit_full | leave_one_state_out | all | rmse | 0.1100 | 832.0000 |
| model_a_ridge_logit_full | rolling_origin | all | bias | 0.0442 | 471.0000 |
| model_a_ridge_logit_full | rolling_origin | all | cls_false_negative_rate | 0.0422 | 471.0000 |
| model_a_ridge_logit_full | rolling_origin | all | cls_precision | 0.9457 | 471.0000 |
| model_a_ridge_logit_full | rolling_origin | all | cls_recall | 0.9578 | 471.0000 |
| model_a_ridge_logit_full | rolling_origin | all | interval_coverage | 0.6853 | 375.0000 |
| model_a_ridge_logit_full | rolling_origin | all | interval_width | 0.3452 | 375.0000 |
| model_a_ridge_logit_full | rolling_origin | all | mae | 0.1287 | 471.0000 |
| model_a_ridge_logit_full | rolling_origin | all | rmse | 0.1562 | 471.0000 |
| model_a_ridge_logit_full | rolling_origin_ipc_projection_subset | all | bias | 0.1541 | 183.0000 |
| model_a_ridge_logit_full | rolling_origin_ipc_projection_subset | all | mae | 0.1586 | 183.0000 |
| model_a_ridge_logit_full | rolling_origin_ipc_projection_subset | all | rmse | 0.1816 | 183.0000 |
| model_a_ridge_logit_ipc_only | leave_one_state_out | all | bias | -0.0096 | 832.0000 |
| model_a_ridge_logit_ipc_only | leave_one_state_out | all | cls_false_negative_rate | 0.0045 | 832.0000 |
| model_a_ridge_logit_ipc_only | leave_one_state_out | all | cls_precision | 0.8397 | 832.0000 |
| model_a_ridge_logit_ipc_only | leave_one_state_out | all | cls_recall | 0.9955 | 832.0000 |
| model_a_ridge_logit_ipc_only | leave_one_state_out | all | mae | 0.0911 | 832.0000 |
| model_a_ridge_logit_ipc_only | leave_one_state_out | all | rmse | 0.1137 | 832.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | bias | 0.0116 | 471.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | cls_false_negative_rate | 0.0000 | 471.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | cls_precision | 0.9405 | 471.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | cls_recall | 1.0000 | 471.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | interval_coverage | 0.8187 | 375.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | interval_width | 0.3274 | 375.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | mae | 0.0963 | 471.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin | all | rmse | 0.1185 | 471.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin_ipc_projection_subset | all | bias | 0.0733 | 183.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin_ipc_projection_subset | all | mae | 0.0824 | 183.0000 |
| model_a_ridge_logit_ipc_only | rolling_origin_ipc_projection_subset | all | rmse | 0.0957 | 183.0000 |
| model_a_ridge_logit_no_spatial | leave_one_state_out | all | bias | -0.0086 | 832.0000 |
| model_a_ridge_logit_no_spatial | leave_one_state_out | all | cls_false_negative_rate | 0.0142 | 832.0000 |
| model_a_ridge_logit_no_spatial | leave_one_state_out | all | cls_precision | 0.8403 | 832.0000 |
| model_a_ridge_logit_no_spatial | leave_one_state_out | all | cls_recall | 0.9858 | 832.0000 |
| model_a_ridge_logit_no_spatial | leave_one_state_out | all | mae | 0.0904 | 832.0000 |
| model_a_ridge_logit_no_spatial | leave_one_state_out | all | rmse | 0.1130 | 832.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | bias | 0.0170 | 471.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | cls_false_negative_rate | 0.0556 | 471.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | cls_precision | 0.9475 | 471.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | cls_recall | 0.9444 | 471.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | interval_coverage | 0.8027 | 375.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | interval_width | 0.4091 | 375.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | mae | 0.1327 | 471.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin | all | rmse | 0.1591 | 471.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin_ipc_projection_subset | all | bias | 0.1355 | 183.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin_ipc_projection_subset | all | mae | 0.1450 | 183.0000 |
| model_a_ridge_logit_no_spatial | rolling_origin_ipc_projection_subset | all | rmse | 0.1646 | 183.0000 |
| model_a_ridge_logit_plus_health | leave_one_state_out | all | bias | -0.0078 | 832.0000 |
| model_a_ridge_logit_plus_health | leave_one_state_out | all | cls_false_negative_rate | 0.0110 | 832.0000 |
| model_a_ridge_logit_plus_health | leave_one_state_out | all | cls_precision | 0.8480 | 832.0000 |
| model_a_ridge_logit_plus_health | leave_one_state_out | all | cls_recall | 0.9890 | 832.0000 |
| model_a_ridge_logit_plus_health | leave_one_state_out | all | mae | 0.0859 | 832.0000 |
| model_a_ridge_logit_plus_health | leave_one_state_out | all | rmse | 0.1064 | 832.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | bias | 0.0613 | 471.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | cls_false_negative_rate | 0.0133 | 471.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | cls_precision | 0.9400 | 471.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | cls_recall | 0.9867 | 471.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | interval_coverage | 0.6613 | 375.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | interval_width | 0.3201 | 375.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | mae | 0.1253 | 471.0000 |
| model_a_ridge_logit_plus_health | rolling_origin | all | rmse | 0.1531 | 471.0000 |
| model_a_ridge_logit_plus_health | rolling_origin_ipc_projection_subset | all | bias | 0.1483 | 183.0000 |
| model_a_ridge_logit_plus_health | rolling_origin_ipc_projection_subset | all | mae | 0.1529 | 183.0000 |
| model_a_ridge_logit_plus_health | rolling_origin_ipc_projection_subset | all | rmse | 0.1780 | 183.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | bias | 0.0615 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | interval_coverage | 0.9703 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | interval_width | 0.5480 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | mae | 0.1187 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | rmse | 0.1455 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_brier | 0.0467 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_f1 | 0.9677 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_false_negative_rate | 0.0090 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_log_loss | 0.1691 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_pr_auc | 0.9950 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_precision | 0.9464 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_prevalence | 0.9384 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_recall | 0.9910 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_roc_auc | 0.9107 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | bias | 0.0316 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | interval_coverage | 0.7983 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | interval_width | 0.3899 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | mae | 0.0699 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | rmse | 0.0923 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_brier | 0.1584 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_f1 | 0.5530 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_false_negative_rate | 0.3269 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_log_loss | 0.4742 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_pr_auc | 0.5941 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_precision | 0.4931 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_prevalence | 0.2420 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_recall | 0.6731 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_roc_auc | 0.8215 | 471.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | interval_coverage_80 | 0.5694 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | interval_coverage_80_conformal | 0.8889 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | interval_coverage_80_model_same_rows | 0.5694 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | interval_width_80_conformal | 1.0679 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | interval_width_80_model_same_rows | 0.4601 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | mae_log | 0.2608 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | mape_pct | 28.8814 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | rmse_log | 0.3602 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | interval_coverage_80 | 0.7500 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | interval_coverage_80_conformal | 0.8819 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | interval_coverage_80_model_same_rows | 0.7500 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | interval_width_80_conformal | 0.8259 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | interval_width_80_model_same_rows | 0.4622 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | mae_log | 0.1929 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | mape_pct | 16.0012 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | rmse_log | 0.3168 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | interval_coverage_80 | 0.7014 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | interval_coverage_80_conformal | 0.9097 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | interval_coverage_80_model_same_rows | 0.7014 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | interval_width_80_conformal | 0.8688 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | interval_width_80_model_same_rows | 0.5747 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | mae_log | 0.2320 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | mape_pct | 24.5591 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | rmse_log | 0.3018 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | interval_coverage_80 | 0.5625 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | interval_coverage_80_conformal | 0.7014 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | interval_coverage_80_model_same_rows | 0.5625 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | interval_width_80_conformal | 1.4180 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | interval_width_80_model_same_rows | 1.0285 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | mae_log | 0.5248 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | mape_pct | 36.1913 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | rmse_log | 0.6934 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | interval_coverage_80 | 0.5069 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | interval_coverage_80_conformal | 0.8681 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | interval_coverage_80_model_same_rows | 0.5069 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | interval_width_80_conformal | 1.2215 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | interval_width_80_model_same_rows | 0.4870 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | mae_log | 0.3251 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | mape_pct | 38.3299 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | rmse_log | 0.4554 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | interval_coverage_80 | 0.6389 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | interval_coverage_80_conformal | 0.8194 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | interval_coverage_80_model_same_rows | 0.6389 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | interval_width_80_conformal | 0.9291 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | interval_width_80_model_same_rows | 0.4942 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | mae_log | 0.2503 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | mape_pct | 21.2046 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | rmse_log | 0.3875 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | interval_coverage_80 | 0.6042 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | interval_coverage_80_conformal | 0.8194 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | interval_coverage_80_model_same_rows | 0.6042 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | interval_width_80_conformal | 0.9686 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | interval_width_80_model_same_rows | 0.6246 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | mae_log | 0.2984 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | mape_pct | 33.9696 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | rmse_log | 0.4007 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | interval_coverage_80 | 0.5417 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | interval_coverage_80_conformal | 0.6389 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | interval_coverage_80_model_same_rows | 0.5417 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | interval_width_80_conformal | 1.5883 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | interval_width_80_model_same_rows | 1.0871 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | mae_log | 0.6261 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | mape_pct | 44.4144 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | rmse_log | 0.7955 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | interval_coverage_80 | 0.8542 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | interval_coverage_80_conformal | 0.8182 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | interval_coverage_80_model_same_rows | 0.8531 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | interval_width_80_conformal | 0.7282 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | interval_width_80_model_same_rows | 0.5615 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | mae_log | 0.1630 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | mape_pct | 16.0785 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | rmse_log | 0.2273 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | interval_coverage_80 | 0.8681 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | interval_coverage_80_conformal | 0.8322 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | interval_coverage_80_model_same_rows | 0.8671 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | interval_width_80_conformal | 0.6592 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | interval_width_80_model_same_rows | 0.5782 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | mae_log | 0.1505 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | mape_pct | 13.4496 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | rmse_log | 0.2224 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | interval_coverage_80 | 0.8264 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | interval_coverage_80_conformal | 0.8601 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | interval_coverage_80_model_same_rows | 0.8252 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | interval_width_80_conformal | 0.7025 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | interval_width_80_model_same_rows | 0.6945 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | mae_log | 0.1907 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | mape_pct | 21.1781 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | rmse_log | 0.2478 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | interval_coverage_80 | 0.6458 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | interval_coverage_80_conformal | 0.6294 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | interval_coverage_80_model_same_rows | 0.6503 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | interval_width_80_conformal | 0.6251 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | interval_width_80_model_same_rows | 0.9376 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | mae_log | 0.3916 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | mape_pct | 29.7194 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | rmse_log | 0.4920 | 144.0000 |

