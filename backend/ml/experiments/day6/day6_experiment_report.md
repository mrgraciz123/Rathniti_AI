# Rathniti AI — Day 6: Controlled ML Improvement Experiments Report

> **Provenance & Scope**: All data and metrics are **SIMULATED**. Experiments were run strictly on an inner chronological split within `train_features_v2.csv`. `test_features_v2.csv` (Sep 24–30) was **not** used for model selection. No v1/v2 models or datasets were overwritten.

## 1. Validation Protocol & Preflight Findings

- **Inner Train**: `2026-09-02` to `2026-09-17` (`16` days, `19,712` rows)
- **Inner Validation**: `2026-09-18` to `2026-09-23` (`6` days, `7,392` rows)
- **Holiday observations**: `1232` in Inner Train (`2026-09-14`), `0` in Inner Validation.
- **Special-event observations**: `0` in Inner Train, `1232` in Inner Validation (`2026-09-19`).
- **Stop archetype rows (Inner Train)**: `{'COMMERCIAL': 7168, 'HUB': 6272, 'RESIDENTIAL': 6272}`.
- **Calendar Limitation**: Because `is_holiday` has 0 validation rows and `is_special_event` has 0 training rows, neither flag can be validly trained and evaluated in this split. E3 instead tests removing the well-represented `day_of_week` + `is_weekend` features.

## 2. Experiment Comparison Metrics (All Horizons)

| horizon | exp_group | exp_id | num_features | mae | rmse | r2 | mean_bias | q4_high_demand_mae | q4_high_demand_bias | q1_low_demand_mae | zero_demand_mae | zero_demand_rows | val_rows | provenance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | E1_ablation | E1_ref_21feat | 21 | 2.9264 | 3.9522 | 0.4699 | -0.5262 | 5.2946 | -4.5868 | 2.3805 | 3.9259 | 60 | 7392 | SIMULATED |
| 15m | E1_ablation | E1_no_stop_hist | 19 | 2.9832 | 3.9912 | 0.4594 | -0.2591 | 5.2283 | -4.4968 | 2.7183 | 4.1822 | 60 | 7392 | SIMULATED |
| 15m | E1_ablation | E1_no_rolling | 19 | 2.9954 | 4.0368 | 0.4469 | -0.6902 | 5.4871 | -4.762 | 2.2858 | 3.7709 | 60 | 7392 | SIMULATED |
| 15m | E1_ablation | E1_no_time_of_day | 16 | 3.0945 | 4.1471 | 0.4163 | -0.372 | 5.5389 | -4.9769 | 2.8646 | 4.6001 | 60 | 7392 | SIMULATED |
| 15m | E2_rf_config | E2_d16_l2 | 21 | 2.9485 | 3.9788 | 0.4627 | -0.509 | 5.2957 | -4.5745 | 2.404 | 3.9309 | 60 | 7392 | SIMULATED |
| 15m | E2_rf_config | E2_dNone_l2 | 21 | 2.9624 | 3.9939 | 0.4586 | -0.493 | 5.2925 | -4.5582 | 2.427 | 3.9483 | 60 | 7392 | SIMULATED |
| 15m | E2_rf_config | E2_d12_l1 | 21 | 2.9255 | 3.9455 | 0.4717 | -0.5096 | 5.2763 | -4.5627 | 2.3877 | 3.9288 | 60 | 7392 | SIMULATED |
| 15m | E2_rf_config | E2_d12_l4 | 21 | 2.9299 | 3.9604 | 0.4677 | -0.5313 | 5.3105 | -4.6017 | 2.3768 | 3.9179 | 60 | 7392 | SIMULATED |
| 15m | E3_calendar | E3_no_dow_wknd | 19 | 2.8847 | 3.8527 | 0.4962 | -0.4147 | 5.0912 | -4.3011 | 2.4482 | 4.1112 | 60 | 7392 | SIMULATED |
| 15m | E4_alt_model | E4_hist_gbr | 21 | 2.9196 | 3.9559 | 0.4689 | -0.5979 | 5.4026 | -4.7002 | 2.3482 | 3.9162 | 60 | 7392 | SIMULATED |
| 30m | E1_ablation | E1_ref_21feat | 21 | 2.9209 | 3.9493 | 0.4718 | -0.5533 | 5.3739 | -4.615 | 2.349 | 3.9428 | 60 | 7392 | SIMULATED |
| 30m | E1_ablation | E1_no_stop_hist | 19 | 2.9471 | 3.9519 | 0.4711 | -0.2496 | 5.2019 | -4.4143 | 2.6629 | 4.2826 | 60 | 7392 | SIMULATED |
| 30m | E1_ablation | E1_no_rolling | 19 | 2.9556 | 3.9954 | 0.4594 | -0.6583 | 5.4587 | -4.7233 | 2.2759 | 3.777 | 60 | 7392 | SIMULATED |
| 30m | E1_ablation | E1_no_time_of_day | 16 | 3.147 | 4.2313 | 0.3937 | -0.4326 | 5.7459 | -5.2743 | 2.9261 | 4.8293 | 60 | 7392 | SIMULATED |
| 30m | E2_rf_config | E2_d16_l2 | 21 | 2.9365 | 3.9671 | 0.4671 | -0.5417 | 5.3609 | -4.5957 | 2.3647 | 3.9113 | 60 | 7392 | SIMULATED |
| 30m | E2_rf_config | E2_dNone_l2 | 21 | 2.95 | 3.9776 | 0.4642 | -0.5273 | 5.3554 | -4.5784 | 2.3762 | 3.9369 | 60 | 7392 | SIMULATED |
| 30m | E2_rf_config | E2_d12_l1 | 21 | 2.9136 | 3.9323 | 0.4764 | -0.5316 | 5.3291 | -4.5513 | 2.3518 | 3.9447 | 60 | 7392 | SIMULATED |
| 30m | E2_rf_config | E2_d12_l4 | 21 | 2.9255 | 3.9594 | 0.4691 | -0.5721 | 5.396 | -4.6429 | 2.3391 | 3.9291 | 60 | 7392 | SIMULATED |
| 30m | E3_calendar | E3_no_dow_wknd | 19 | 2.8536 | 3.8297 | 0.5033 | -0.4225 | 5.1187 | -4.3362 | 2.4178 | 4.1544 | 60 | 7392 | SIMULATED |
| 30m | E4_alt_model | E4_hist_gbr | 21 | 2.9085 | 3.9404 | 0.4742 | -0.5846 | 5.4096 | -4.651 | 2.3068 | 3.8763 | 60 | 7392 | SIMULATED |
| 60m | E1_ablation | E1_ref_21feat | 21 | 2.9066 | 3.9535 | 0.4665 | -0.6516 | 5.4967 | -4.7407 | 2.1628 | 3.693 | 65 | 7392 | SIMULATED |
| 60m | E1_ablation | E1_no_stop_hist | 19 | 2.9031 | 3.9094 | 0.4784 | -0.2667 | 5.2208 | -4.4968 | 2.5229 | 3.972 | 65 | 7392 | SIMULATED |
| 60m | E1_ablation | E1_no_rolling | 19 | 2.9086 | 3.953 | 0.4667 | -0.6705 | 5.4979 | -4.7657 | 2.151 | 3.6861 | 65 | 7392 | SIMULATED |
| 60m | E1_ablation | E1_no_time_of_day | 16 | 3.3198 | 4.4922 | 0.3112 | -0.589 | 6.4084 | -6.1084 | 2.9383 | 4.6879 | 65 | 7392 | SIMULATED |
| 60m | E2_rf_config | E2_d16_l2 | 21 | 2.9273 | 3.9789 | 0.4597 | -0.6306 | 5.5033 | -4.7061 | 2.1945 | 3.7208 | 65 | 7392 | SIMULATED |
| 60m | E2_rf_config | E2_dNone_l2 | 21 | 2.9375 | 3.9907 | 0.4564 | -0.6254 | 5.5068 | -4.6985 | 2.2066 | 3.7341 | 65 | 7392 | SIMULATED |
| 60m | E2_rf_config | E2_d12_l1 | 21 | 2.9042 | 3.9515 | 0.4671 | -0.6416 | 5.4869 | -4.7203 | 2.1671 | 3.7053 | 65 | 7392 | SIMULATED |
| 60m | E2_rf_config | E2_d12_l4 | 21 | 2.9138 | 3.9639 | 0.4637 | -0.6593 | 5.5173 | -4.7526 | 2.158 | 3.7251 | 65 | 7392 | SIMULATED |
| 60m | E3_calendar | E3_no_dow_wknd | 19 | 2.808 | 3.7813 | 0.512 | -0.4765 | 5.1625 | -4.4232 | 2.2411 | 3.831 | 65 | 7392 | SIMULATED |
| 60m | E4_alt_model | E4_hist_gbr | 21 | 2.8772 | 3.9223 | 0.4749 | -0.6692 | 5.5264 | -4.8537 | 2.1602 | 3.772 | 65 | 7392 | SIMULATED |

## 3. Peak & Route Slice Metrics (15m Horizon)

| horizon | exp_id | slice_type | slice_value | mae | rmse | mean_bias | rows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | E1_ref_21feat | time_peak | morning_peak | 3.3465 | 4.4768 | -0.8469 | 1584 |
| 15m | E1_ref_21feat | time_peak | evening_peak | 3.5739 | 4.7027 | -0.5254 | 1584 |
| 15m | E1_ref_21feat | route | LCTSL-101 | 2.8018 | 3.8005 | -0.4535 | 2688 |
| 15m | E1_ref_21feat | route | ROUTE-LKO-101 | 3.2058 | 4.2916 | -0.5797 | 2016 |
| 15m | E1_ref_21feat | route | ROUTE-LKO-204 | 2.7782 | 3.6897 | -0.4727 | 1344 |
| 15m | E1_ref_21feat | route | ROUTE-LKO-308 | 2.9044 | 3.9725 | -0.6446 | 1344 |
| 15m | E1_no_stop_hist | time_peak | morning_peak | 3.3537 | 4.4831 | -0.4529 | 1584 |
| 15m | E1_no_stop_hist | time_peak | evening_peak | 3.6615 | 4.7598 | -0.2617 | 1584 |
| 15m | E1_no_stop_hist | route | LCTSL-101 | 2.8537 | 3.8504 | -0.1755 | 2688 |
| 15m | E1_no_stop_hist | route | ROUTE-LKO-101 | 3.2785 | 4.3554 | -0.4481 | 2016 |
| 15m | E1_no_stop_hist | route | ROUTE-LKO-204 | 2.8432 | 3.7053 | -0.1308 | 1344 |
| 15m | E1_no_stop_hist | route | ROUTE-LKO-308 | 2.9391 | 3.972 | -0.2712 | 1344 |
| 15m | E1_no_rolling | time_peak | morning_peak | 3.4049 | 4.5372 | -0.9522 | 1584 |
| 15m | E1_no_rolling | time_peak | evening_peak | 3.693 | 4.8156 | -0.699 | 1584 |
| 15m | E1_no_rolling | route | LCTSL-101 | 2.8961 | 3.9073 | -0.6409 | 2688 |
| 15m | E1_no_rolling | route | ROUTE-LKO-101 | 3.2675 | 4.3553 | -0.7468 | 2016 |
| 15m | E1_no_rolling | route | ROUTE-LKO-204 | 2.8259 | 3.7521 | -0.5937 | 1344 |
| 15m | E1_no_rolling | route | ROUTE-LKO-308 | 2.9554 | 4.0696 | -0.8002 | 1344 |
| 15m | E1_no_time_of_day | time_peak | morning_peak | 3.487 | 4.6285 | -0.6922 | 1584 |
| 15m | E1_no_time_of_day | time_peak | evening_peak | 3.7182 | 4.9091 | -0.9045 | 1584 |
| 15m | E1_no_time_of_day | route | LCTSL-101 | 2.9437 | 3.9742 | -0.2984 | 2688 |
| 15m | E1_no_time_of_day | route | ROUTE-LKO-101 | 3.4159 | 4.5217 | -0.3587 | 2016 |
| 15m | E1_no_time_of_day | route | ROUTE-LKO-204 | 2.969 | 3.9076 | -0.4108 | 1344 |
| 15m | E1_no_time_of_day | route | ROUTE-LKO-308 | 3.0397 | 4.1312 | -0.5005 | 1344 |
| 15m | E2_d16_l2 | time_peak | morning_peak | 3.3702 | 4.5106 | -0.8232 | 1584 |
| 15m | E2_d16_l2 | time_peak | evening_peak | 3.5945 | 4.7259 | -0.4958 | 1584 |
| 15m | E2_d16_l2 | route | LCTSL-101 | 2.8272 | 3.826 | -0.437 | 2688 |
| 15m | E2_d16_l2 | route | ROUTE-LKO-101 | 3.2342 | 4.3278 | -0.5792 | 2016 |
| 15m | E2_d16_l2 | route | ROUTE-LKO-204 | 2.7861 | 3.6947 | -0.435 | 1344 |
| 15m | E2_d16_l2 | route | ROUTE-LKO-308 | 2.9249 | 4.0058 | -0.6217 | 1344 |
| 15m | E2_dNone_l2 | time_peak | morning_peak | 3.3894 | 4.5281 | -0.8113 | 1584 |
| 15m | E2_dNone_l2 | time_peak | evening_peak | 3.5988 | 4.7408 | -0.4653 | 1584 |
| 15m | E2_dNone_l2 | route | LCTSL-101 | 2.8426 | 3.8391 | -0.4287 | 2688 |
| 15m | E2_dNone_l2 | route | ROUTE-LKO-101 | 3.2455 | 4.3418 | -0.5635 | 2016 |
| 15m | E2_dNone_l2 | route | ROUTE-LKO-204 | 2.7991 | 3.7147 | -0.4061 | 1344 |
| 15m | E2_dNone_l2 | route | ROUTE-LKO-308 | 2.9404 | 4.0221 | -0.6027 | 1344 |
| 15m | E2_d12_l1 | time_peak | morning_peak | 3.3406 | 4.4639 | -0.821 | 1584 |
| 15m | E2_d12_l1 | time_peak | evening_peak | 3.5811 | 4.7054 | -0.5078 | 1584 |
| 15m | E2_d12_l1 | route | LCTSL-101 | 2.8033 | 3.7972 | -0.4418 | 2688 |
| 15m | E2_d12_l1 | route | ROUTE-LKO-101 | 3.2099 | 4.2853 | -0.5547 | 2016 |
| 15m | E2_d12_l1 | route | ROUTE-LKO-204 | 2.7711 | 3.6807 | -0.4574 | 1344 |
| 15m | E2_d12_l1 | route | ROUTE-LKO-308 | 2.8975 | 3.9608 | -0.6299 | 1344 |
| 15m | E2_d12_l4 | time_peak | morning_peak | 3.3534 | 4.4874 | -0.8521 | 1584 |
| 15m | E2_d12_l4 | time_peak | evening_peak | 3.5816 | 4.7208 | -0.5338 | 1584 |
| 15m | E2_d12_l4 | route | LCTSL-101 | 2.8094 | 3.8152 | -0.4597 | 2688 |
| 15m | E2_d12_l4 | route | ROUTE-LKO-101 | 3.2115 | 4.2984 | -0.5911 | 2016 |
| 15m | E2_d12_l4 | route | ROUTE-LKO-204 | 2.7725 | 3.6859 | -0.4656 | 1344 |
| 15m | E2_d12_l4 | route | ROUTE-LKO-308 | 2.9058 | 3.9815 | -0.6507 | 1344 |
| 15m | E3_no_dow_wknd | time_peak | morning_peak | 3.2554 | 4.3058 | -0.6876 | 1584 |
| 15m | E3_no_dow_wknd | time_peak | evening_peak | 3.4882 | 4.5346 | -0.3831 | 1584 |
| 15m | E3_no_dow_wknd | route | LCTSL-101 | 2.7802 | 3.7084 | -0.3259 | 2688 |
| 15m | E3_no_dow_wknd | route | ROUTE-LKO-101 | 3.1471 | 4.1698 | -0.4533 | 2016 |
| 15m | E3_no_dow_wknd | route | ROUTE-LKO-204 | 2.7179 | 3.582 | -0.3786 | 1344 |
| 15m | E3_no_dow_wknd | route | ROUTE-LKO-308 | 2.8669 | 3.9012 | -0.5707 | 1344 |
| 15m | E4_hist_gbr | time_peak | morning_peak | 3.3332 | 4.4933 | -0.9104 | 1584 |
| 15m | E4_hist_gbr | time_peak | evening_peak | 3.5665 | 4.685 | -0.58 | 1584 |
| 15m | E4_hist_gbr | route | LCTSL-101 | 2.7963 | 3.8154 | -0.5332 | 2688 |
| 15m | E4_hist_gbr | route | ROUTE-LKO-101 | 3.2068 | 4.2987 | -0.6813 | 2016 |
| 15m | E4_hist_gbr | route | ROUTE-LKO-204 | 2.7782 | 3.6946 | -0.5358 | 1344 |
| 15m | E4_hist_gbr | route | ROUTE-LKO-308 | 2.8771 | 3.948 | -0.6644 | 1344 |

## 4. Best Validation Candidates (Do Not Auto-Promote)

- **15m**: `E3_no_dow_wknd` (MAE=`2.8847`, RMSE=`3.8527`, R²=`0.4962`, Q4 MAE=`5.0912`)
- **30m**: `E3_no_dow_wknd` (MAE=`2.8536`, RMSE=`3.8297`, R²=`0.5033`, Q4 MAE=`5.1187`)
- **60m**: `E3_no_dow_wknd` (MAE=`2.808`, RMSE=`3.7813`, R²=`0.512`, Q4 MAE=`5.1625`)
