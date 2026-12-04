# Model registry and validation metrics (generated 2026-12-04T16:07:13+00:00)

## Registered models

| model_id | version | family | status | research_grade | n_train | training_period | validation_strategy |
|---|---|---|---|---|---|---|---|
| model_b_bayes_phase3plus | 1.0.0 | bayesian_hierarchical | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round |
| model_b_bayes_phase4plus | 1.0.0 | bayesian_hierarchical | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round |
| benchmark_ipc_projection | 1.0.0 | benchmark | benchmark | reference | 0 | n/a | same folds |
| model_f_displacement | 1.0.0 | descriptive_index | analysis | experimental | 189 | latest | Spearman(log1p idp_share, Δ Phase3+) = -0.015 (p=0.722, n=568) |
| model_d_env_stress | 1.0.0 | environmental_index | analysis | experimental | 11856 | 2015–present | lag correlation with subsequent IPC change (bootstrap CI) |
| model_a_cls_baseline_persistence | 1.0.0 | food_security_classification | baseline | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_a_cls_lightgbm_classifier | 1.0.0 | food_security_classification | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_a_cls_logistic_full | 1.0.0 | food_security_classification | primary | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_a_baseline_persistence | 1.0.0 | food_security_forecast | primary | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_baseline_state_climatology | 1.0.0 | food_security_forecast | baseline | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_lightgbm_full | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_full | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_ipc_only | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ridge_logit_no_spatial | 1.0.0 | food_security_forecast | candidate | experimental | 832 | 2022-04 – 2026-02 | rolling origin by IPC round (≥2 training rounds); leave-one-state-out |
| model_a_ordinal_logit | 1.0.0 | food_security_ordinal | primary | experimental | 832 | 2022-04 – 2026-02 | rolling origin |
| model_c_spatial | 1.0.0 | spatial_analysis | analysis | experimental | 1020 | 2021-04 – 2026-02 | permutation inference |
| model_e_price_millet | 1.0.0 | time_series | primary | experimental | 121 | 2016-10 – 2026-10 | rolling origin, 24 origins, horizons 1–6 |
| model_e_price_sorghum | 1.0.0 | time_series | primary | experimental | 121 | 2016-10 – 2026-10 | rolling origin, 24 origins, horizons 1–6 |
| model_e_price_wheat_flour | 1.0.0 | time_series | primary | experimental | 76 | 2020-07 – 2026-10 | rolling origin, 24 origins, horizons 1–6 |

## Model A cross-validation summary

| model | split_strategy | n | folds | mae | rmse | bias | cls_recall | cls_precision | cls_false_negative_rate | interval_coverage | interval_width |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ridge_logit_full | leave_one_state_out | 832 | 18 | 0.0881 | 0.1100 | -0.0071 | 0.9895 | 0.8376 | 0.0105 |  |  |
| lightgbm_full | leave_one_state_out | 832 | 18 | 0.0891 | 0.1098 | 0.0028 | 0.9843 | 0.8680 | 0.0157 |  |  |
| ridge_logit_no_spatial | leave_one_state_out | 832 | 18 | 0.0904 | 0.1130 | -0.0086 | 0.9858 | 0.8403 | 0.0142 |  |  |
| ridge_logit_ipc_only | leave_one_state_out | 832 | 18 | 0.0911 | 0.1137 | -0.0096 | 0.9955 | 0.8397 | 0.0045 |  |  |
| baseline_persistence | leave_one_state_out | 832 | 18 | 0.1023 | 0.1323 | -0.0542 | 0.7660 | 0.9402 | 0.2340 |  |  |
| baseline_state_climatology | leave_one_state_out | 832 | 18 | 0.1323 | 0.1551 | -0.0011 | 1.0000 | 0.8329 | 0.0000 |  |  |
| benchmark_ipc_projection | rolling_origin | 183 | 1 | 0.0237 | 0.0496 | 0.0018 |  |  |  |  |  |
| baseline_persistence | rolling_origin | 471 | 3 | 0.0946 | 0.1221 | -0.0269 | 0.9377 | 0.9647 | 0.0623 | 0.8533 | 0.3588 |
| ridge_logit_ipc_only | rolling_origin | 471 | 3 | 0.0963 | 0.1185 | 0.0116 | 1.0000 | 0.9405 | 0.0000 | 0.8187 | 0.3274 |
| lightgbm_full | rolling_origin | 471 | 3 | 0.1135 | 0.1394 | -0.0162 | 0.9978 | 0.9425 | 0.0022 | 0.9093 | 0.4312 |
| ridge_logit_full | rolling_origin | 471 | 3 | 0.1287 | 0.1562 | 0.0442 | 0.9578 | 0.9457 | 0.0422 | 0.6853 | 0.3452 |
| ridge_logit_no_spatial | rolling_origin | 471 | 3 | 0.1327 | 0.1591 | 0.0170 | 0.9444 | 0.9475 | 0.0556 | 0.8027 | 0.4091 |
| baseline_state_climatology | rolling_origin | 471 | 3 | 0.1354 | 0.1647 | -0.1046 | 0.9506 | 0.9509 | 0.0494 | 0.8213 | 0.4920 |
| baseline_persistence | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0548 | 0.0730 | 0.0384 |  |  |  |  |  |
| ridge_logit_ipc_only | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0824 | 0.0957 | 0.0733 |  |  |  |  |  |
| lightgbm_full | rolling_origin_ipc_projection_subset | 183 | 1 | 0.0949 | 0.1176 | 0.0543 |  |  |  |  |  |
| baseline_state_climatology | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1029 | 0.1268 | -0.0535 |  |  |  |  |  |
| ridge_logit_no_spatial | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1450 | 0.1646 | 0.1355 |  |  |  |  |  |
| ridge_logit_full | rolling_origin_ipc_projection_subset | 183 | 1 | 0.1586 | 0.1816 | 0.1541 |  |  |  |  |  |

## Model B vs persistence (same rows, rolling origin; threshold: share ≥ 20%, decision at p ≥ 0.5)

| target | metric | bayes | persistence |
|---|---|---|---|
| phase3plus_share | bias | 0.0995 | -0.0269 |
| phase3plus_share | mae | 0.1689 | 0.0946 |
| phase3plus_share | thr_brier | 0.0490 | 0.0866 |
| phase3plus_share | thr_false_negative_rate | 0.0112 | 0.0623 |
| phase3plus_share | thr_precision | 0.9444 | 0.9647 |
| phase3plus_share | thr_recall | 0.9888 | 0.9377 |
| phase3plus_share | thr_roc_auc | 0.8733 | 0.7035 |
| phase4plus_share | bias | 0.0557 | -0.0025 |
| phase4plus_share | mae | 0.0963 | 0.0593 |
| phase4plus_share | thr_brier | 0.1913 | 0.1917 |
| phase4plus_share | thr_false_negative_rate | 0.3429 | 0.4861 |
| phase4plus_share | thr_precision | 0.4309 | 0.6052 |
| phase4plus_share | thr_recall | 0.6571 | 0.5139 |
| phase4plus_share | thr_roc_auc | 0.7992 | 0.7025 |

## Model B MCMC diagnostics

| model_id | chains | draws | max_abs_geweke_z | max_split_rhat | min_ess_beta | sigma_mean | tau_locality_mean | tau_round_mean | tau_state_mean |
|---|---|---|---|---|---|---|---|---|---|
| model_b_bayes_phase3plus | 4 | 4000 | 2.6580 | 1.0015 | 2041.2637 | 0.4824 | 0.1651 | 0.4592 | 0.2703 |
| model_b_bayes_phase4plus | 4 | 4000 | 2.6921 | 1.0018 | 2110.4162 | 0.6648 | 0.1804 | 0.4449 | 0.2931 |

## Model B prior sensitivity

| variant | mean_predicted_share | mean_p_ge_20pct | n_localities_p_ge_20pct_over_0.8 | mean_ci90_width |
|---|---|---|---|---|
| baseline (β sd 1, IG(2,0.5)) | 0.5047 | 0.9027 | 158 | 0.4905 |
| tight β (sd 0.25) | 0.5048 | 0.9028 | 159 | 0.4908 |
| wide β (sd 4) | 0.5047 | 0.9028 | 158 | 0.4905 |
| diffuse variances IG(1,0.1) | 0.5029 | 0.9131 | 160 | 0.4408 |
| informative variances IG(5,2) | 0.5036 | 0.8866 | 148 | 0.5496 |
| drift prior tight (sd 0.1, ≈ persistence) | 0.4639 | 0.8700 | 139 | 0.4747 |
| drift prior wide (sd 5) | 0.5072 | 0.9041 | 158 | 0.4927 |
| no spatial term | 0.5006 | 0.8822 | 146 | 0.5038 |
| spatial gradient only | 0.4788 | 0.8888 | 147 | 0.4873 |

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
| 2024-04 | residual_bayes_b | 0.5370 | 0.0010 |
| 2024-04 | residual_persistence | 0.3208 | 0.0010 |
| 2025-09 | change_vs_previous_round | 0.3877 | 0.0010 |
| 2025-09 | phase3plus_share | 0.6232 | 0.0010 |
| 2025-09 | residual_bayes_b | 0.5364 | 0.0010 |
| 2025-09 | residual_persistence | 0.3877 | 0.0010 |
| 2026-02 | change_vs_previous_round | 0.1601 | 0.0010 |
| 2026-02 | phase3plus_share | 0.6406 | 0.0010 |
| 2026-02 | residual_bayes_b | 0.4420 | 0.0010 |
| 2026-02 | residual_persistence | 0.1601 | 0.0010 |

## Model D lag correlations

| variable | lag_months | target | spearman_rho | ci95_low | ci95_high | p_value | n |
|---|---|---|---|---|---|---|---|
| rain_3m_pct | 1 | Δ Phase 3+ share | -0.0002 | -0.0817 | 0.0736 | 0.9962 | 736 |
| rain_3m_pct | 3 | Δ Phase 3+ share | -0.0533 | -0.1309 | 0.0177 | 0.1483 | 736 |
| rain_3m_pct | 6 | Δ Phase 3+ share | -0.1065 | -0.1716 | -0.0333 | 0.0038 | 736 |
| rain_3m_pct | 9 | Δ Phase 3+ share | 0.2553 | 0.1823 | 0.3237 | 0.0000 | 736 |
| rain_3m_pct | 12 | Δ Phase 3+ share | 0.0262 | -0.0473 | 0.0961 | 0.4774 | 736 |
| rain_season_pct | 1 | Δ Phase 3+ share | 0.0009 | -0.0678 | 0.0715 | 0.9807 | 736 |
| rain_season_pct | 3 | Δ Phase 3+ share | 0.0135 | -0.0593 | 0.0957 | 0.7150 | 736 |
| rain_season_pct | 6 | Δ Phase 3+ share | 0.0189 | -0.0549 | 0.0879 | 0.6093 | 736 |
| rain_season_pct | 9 | Δ Phase 3+ share | -0.1614 | -0.2413 | -0.0833 | 0.0004 | 483 |
| rain_season_pct | 12 | Δ Phase 3+ share | -0.1675 | -0.2352 | -0.0950 | 0.0000 | 736 |
| ndvi_pct | 1 | Δ Phase 3+ share | 0.0221 | -0.0572 | 0.1009 | 0.5491 | 736 |
| ndvi_pct | 3 | Δ Phase 3+ share | -0.1620 | -0.2313 | -0.0933 | 0.0000 | 736 |
| ndvi_pct | 6 | Δ Phase 3+ share | -0.0158 | -0.0908 | 0.0564 | 0.6681 | 736 |
| ndvi_pct | 9 | Δ Phase 3+ share | 0.0553 | -0.0142 | 0.1221 | 0.1340 | 736 |
| ndvi_pct | 12 | Δ Phase 3+ share | -0.1932 | -0.2633 | -0.1154 | 0.0000 | 736 |
| ndvi_season_pct | 1 | Δ Phase 3+ share | -0.0677 | -0.1417 | 0.0013 | 0.0663 | 736 |
| ndvi_season_pct | 3 | Δ Phase 3+ share | -0.0542 | -0.1268 | 0.0136 | 0.1419 | 736 |
| ndvi_season_pct | 6 | Δ Phase 3+ share | 0.0333 | -0.0457 | 0.1021 | 0.3677 | 736 |
| ndvi_season_pct | 9 | Δ Phase 3+ share | -0.1350 | -0.2347 | -0.0415 | 0.0029 | 483 |
| ndvi_season_pct | 12 | Δ Phase 3+ share | -0.1701 | -0.2413 | -0.0960 | 0.0000 | 736 |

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
| model_b_bayes_phase3plus | rolling_origin | all | bias | 0.0995 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | interval_coverage | 0.8153 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | interval_width | 0.5022 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | mae | 0.1689 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | rmse | 0.2004 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_brier | 0.0490 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_f1 | 0.9656 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_false_negative_rate | 0.0112 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_log_loss | 0.1748 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_pr_auc | 0.9931 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_precision | 0.9444 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_prevalence | 0.9384 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_recall | 0.9888 | 471.0000 |
| model_b_bayes_phase3plus | rolling_origin | all | thr_roc_auc | 0.8733 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | bias | 0.0557 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | interval_coverage | 0.7537 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | interval_width | 0.3794 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | mae | 0.0963 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | rmse | 0.1250 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_brier | 0.1913 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_f1 | 0.4922 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_false_negative_rate | 0.3429 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_log_loss | 0.5626 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_pr_auc | 0.5709 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_precision | 0.4309 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_prevalence | 0.2420 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_recall | 0.6571 | 471.0000 |
| model_b_bayes_phase4plus | rolling_origin | all | thr_roc_auc | 0.7992 | 471.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | interval_coverage_80 | 0.5625 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | mae_log | 0.2577 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | mape_pct | 28.6650 | 144.0000 |
| model_e_price_millet | rolling_origin | model=ets_damped | rmse_log | 0.3469 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | interval_coverage_80 | 0.7500 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | mae_log | 0.1892 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | mape_pct | 15.9694 | 144.0000 |
| model_e_price_millet | rolling_origin | model=naive | rmse_log | 0.2960 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | interval_coverage_80 | 0.7083 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | mae_log | 0.2272 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | mape_pct | 24.1813 | 144.0000 |
| model_e_price_millet | rolling_origin | model=sarima | rmse_log | 0.2857 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | interval_coverage_80 | 0.5486 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | mae_log | 0.5363 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | mape_pct | 36.7638 | 144.0000 |
| model_e_price_millet | rolling_origin | model=seasonal_naive | rmse_log | 0.7044 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | interval_coverage_80 | 0.4861 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | mae_log | 0.3225 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | mape_pct | 36.9158 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=ets_damped | rmse_log | 0.4437 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | interval_coverage_80 | 0.6458 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | mae_log | 0.2433 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | mape_pct | 21.0003 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=naive | rmse_log | 0.3632 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | interval_coverage_80 | 0.5903 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | mae_log | 0.2915 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | mape_pct | 33.6561 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=sarima | rmse_log | 0.3831 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | interval_coverage_80 | 0.5347 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | mae_log | 0.6393 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | mape_pct | 44.9597 | 144.0000 |
| model_e_price_sorghum | rolling_origin | model=seasonal_naive | rmse_log | 0.8100 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | interval_coverage_80 | 0.8542 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | mae_log | 0.1634 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | mape_pct | 16.2007 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=ets_damped | rmse_log | 0.2209 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | interval_coverage_80 | 0.8611 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | mae_log | 0.1518 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | mape_pct | 13.6293 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=naive | rmse_log | 0.2171 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | interval_coverage_80 | 0.8264 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | mae_log | 0.1926 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | mape_pct | 21.3799 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=sarima | rmse_log | 0.2458 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | interval_coverage_80 | 0.6319 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | mae_log | 0.3948 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | mape_pct | 29.9616 | 144.0000 |
| model_e_price_wheat_flour | rolling_origin | model=seasonal_naive | rmse_log | 0.4928 | 144.0000 |

