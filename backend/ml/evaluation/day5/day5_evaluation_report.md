# Rathniti AI — Day 5: Model Error Analysis Report (v2 Random Forest)

> **Provenance Notice**: All datasets (`train_features_v2.csv`, `test_features_v2.csv`), saved models (`demand_rf_*_v2.joblib`), and evaluation results in this report are **SIMULATED**. They must not be interpreted as real-world transit accuracy.

## 1. Rolling Forecast Evaluation Protocol

- **Evaluation split**: Chronological test set (`2026-09-24` to `2026-09-30`, `N = 8,624` rows across 4 routes, 22 stops, hours 07:00–20:45).
- **Training split**: `2026-09-02` to `2026-09-23`, `N = 27,104` rows (models loaded read-only; no retraining performed).
- **Sequential Rolling Forecast Protocol**: At every test timestamp `t`, the model receives the actual observed arrivals at `t` (`arrivals_t`), observed intraday lags (`15m`, `30m`, `45m`, `60m`), observed 1h rolling statistics, previous-day same-slot arrivals, and point-in-time expanding stop history (`< t`) to forecast `t + 15m`, `t + 30m`, and `t + 60m`.
- **Distinction from Fixed-Origin Multi-Step Forecasting**: In a fixed-origin multi-step forecast from a single origin `t0`, intermediate arrivals at `t0 + 15m` and `t0 + 30m` are *unknown* and would require recursive prediction (which accumulates error). Our evaluation instead measures **rolling single-origin-per-step accuracy** where fresh observations arrive every 15 minutes.

## 2. Overall Model Performance (Identical Test Rows, N = 8,624)

Conventions: `Residual = Actual - Predicted` (positive = underprediction); `Mean Bias = Predicted - Actual` (negative = underprediction). MAPE is intentionally excluded because `y_true = 0` occurs in 125–144 test rows per horizon.

| horizon | target_column | model | mae | rmse | r2 | mean_bias | mean_residual | median_ae | p90_ae | mean_actual | mean_pred | test_rows | provenance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | target_arrivals_15m | mean_baseline | 3.9804 | 5.1348 | -0.0124 | 0.5688 | -0.5688 | 3.8207 | 7.1793 | 7.2519 | 7.8207 | 8624 | SIMULATED |
| 15m | target_arrivals_15m | persistence_baseline | 3.5957 | 4.9161 | 0.072 | 0.0439 | -0.0439 | 3.0 | 8.0 | 7.2519 | 7.2958 | 8624 | SIMULATED |
| 15m | target_arrivals_15m | prev_day_baseline | 3.8612 | 5.2572 | -0.0613 | 0.0293 | -0.0293 | 3.0 | 8.0 | 7.2519 | 7.2812 | 8624 | SIMULATED |
| 15m | target_arrivals_15m | random_forest_v2 | 2.7774 | 3.6683 | 0.4833 | 0.3708 | -0.3708 | 2.1973 | 5.7928 | 7.2519 | 7.6226 | 8624 | SIMULATED |
| 30m | target_arrivals_30m | mean_baseline | 3.9827 | 5.1398 | -0.0117 | 0.5528 | -0.5528 | 3.7643 | 7.2357 | 7.2115 | 7.7643 | 8624 | SIMULATED |
| 30m | target_arrivals_30m | persistence_baseline | 3.6423 | 4.9221 | 0.0722 | 0.0843 | -0.0843 | 3.0 | 8.0 | 7.2115 | 7.2958 | 8624 | SIMULATED |
| 30m | target_arrivals_30m | prev_day_baseline | 3.9134 | 5.3244 | -0.0857 | 0.0697 | -0.0697 | 3.0 | 8.0 | 7.2115 | 7.2812 | 8624 | SIMULATED |
| 30m | target_arrivals_30m | random_forest_v2 | 2.7804 | 3.669 | 0.4845 | 0.3818 | -0.3818 | 2.215 | 5.7964 | 7.2115 | 7.5933 | 8624 | SIMULATED |
| 60m | target_arrivals_60m | mean_baseline | 3.9591 | 5.1112 | -0.0114 | 0.5437 | -0.5437 | 3.5986 | 6.5986 | 7.055 | 7.5986 | 8624 | SIMULATED |
| 60m | target_arrivals_60m | persistence_baseline | 3.7768 | 5.1561 | -0.0293 | 0.2408 | -0.2408 | 3.0 | 8.0 | 7.055 | 7.2958 | 8624 | SIMULATED |
| 60m | target_arrivals_60m | prev_day_baseline | 4.0303 | 5.4891 | -0.1665 | 0.2262 | -0.2262 | 3.0 | 9.0 | 7.055 | 7.2812 | 8624 | SIMULATED |
| 60m | target_arrivals_60m | random_forest_v2 | 2.793 | 3.6923 | 0.4722 | 0.4625 | -0.4625 | 2.2088 | 5.8587 | 7.055 | 7.5175 | 8624 | SIMULATED |

## 3. Route-wise Evaluation

- **Best performing route (15m MAE)**: `LCTSL-101` (MAE = `2.6626`, RMSE = `3.5278`, R² = `0.4707`).
- **Worst performing route (15m MAE)**: `ROUTE-LKO-101` (MAE = `3.0378`, RMSE = `4.0004`, R² = `0.5086` — also highest mean demand `8.1688`).

| horizon | route_id | model | mae | rmse | r2 | mean_bias | mean_residual | median_ae | p90_ae | mean_actual | mean_pred | rows | provenance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | LCTSL-101 | random_forest_v2 | 2.6626 | 3.5278 | 0.4707 | 0.3225 | -0.3225 | 2.1104 | 5.4902 | 6.9075 | 7.23 | 3136 | SIMULATED |
| 15m | ROUTE-LKO-101 | random_forest_v2 | 3.0378 | 4.0004 | 0.5086 | 0.4277 | -0.4277 | 2.4689 | 6.2742 | 8.1688 | 8.5965 | 2352 | SIMULATED |
| 15m | ROUTE-LKO-204 | random_forest_v2 | 2.6667 | 3.4793 | 0.4396 | 0.4812 | -0.4812 | 2.0621 | 5.6202 | 6.7915 | 7.2726 | 1568 | SIMULATED |
| 15m | ROUTE-LKO-308 | random_forest_v2 | 2.7271 | 3.6068 | 0.458 | 0.2716 | -0.2716 | 2.1709 | 5.7896 | 7.0255 | 7.2971 | 1568 | SIMULATED |
| 30m | LCTSL-101 | random_forest_v2 | 2.6794 | 3.5451 | 0.4671 | 0.3455 | -0.3455 | 2.1427 | 5.6516 | 6.8632 | 7.2087 | 3136 | SIMULATED |
| 30m | ROUTE-LKO-101 | random_forest_v2 | 3.04 | 4.0029 | 0.5086 | 0.4397 | -0.4397 | 2.454 | 6.3521 | 8.1259 | 8.5655 | 2352 | SIMULATED |
| 30m | ROUTE-LKO-204 | random_forest_v2 | 2.6426 | 3.4663 | 0.4431 | 0.4935 | -0.4935 | 2.0781 | 5.6192 | 6.757 | 7.2505 | 1568 | SIMULATED |
| 30m | ROUTE-LKO-308 | random_forest_v2 | 2.7308 | 3.5849 | 0.469 | 0.256 | -0.256 | 2.1821 | 5.646 | 6.9911 | 7.2471 | 1568 | SIMULATED |
| 60m | LCTSL-101 | random_forest_v2 | 2.6649 | 3.5289 | 0.4658 | 0.3924 | -0.3924 | 2.1156 | 5.5755 | 6.7054 | 7.0977 | 3136 | SIMULATED |
| 60m | ROUTE-LKO-101 | random_forest_v2 | 3.0866 | 4.0692 | 0.4879 | 0.5531 | -0.5531 | 2.4649 | 6.3972 | 7.9452 | 8.4982 | 2352 | SIMULATED |
| 60m | ROUTE-LKO-204 | random_forest_v2 | 2.6724 | 3.5035 | 0.4243 | 0.6316 | -0.6316 | 2.1283 | 5.6479 | 6.6001 | 7.2317 | 1568 | SIMULATED |
| 60m | ROUTE-LKO-308 | random_forest_v2 | 2.7293 | 3.6005 | 0.4585 | 0.2977 | -0.2977 | 2.1752 | 5.7777 | 6.8737 | 7.1715 | 1568 | SIMULATED |

## 4. Time-of-Day Error Analysis & Peak-Hour Inspection

Inspecting `backend/ml/preprocessing/generate_demand.py` (`_time_of_day_multiplier`) shows:
- `is_peak = 1` for `8 <= hour <= 10` (morning) and `17 <= hour <= 19` (evening), matching the synthetic generator's Gaussian peaks centered at `08:45` and `18:00`.
- Because `prepare_features.py` drops 4 boundary intervals at the start (`06:00–06:45`) and 4 at the end (`21:00–21:45`), only hours `7..20` remain in `test_features_v2.csv`. Note that `hour == 7` (07:00–07:45) and `hour == 16` (16:00–16:45) sit on the rising shoulders of the Gaussian peaks even though `is_peak == 0`.

Hourly test mean arrivals (`target_arrivals_15m`) vs `is_peak`:

| hour | mean_arrivals | is_peak_flag |
| --- | --- | --- |
| 7 | 8.04 | 0 |
| 8 | 10.08 | 1 |
| 9 | 9.11 | 1 |
| 10 | 6.79 | 1 |
| 11 | 5.09 | 0 |
| 12 | 4.8 | 0 |
| 13 | 4.75 | 0 |
| 14 | 4.93 | 0 |
| 15 | 6.29 | 0 |
| 16 | 8.35 | 0 |
| 17 | 10.81 | 1 |
| 18 | 10.14 | 1 |
| 19 | 7.33 | 1 |
| 20 | 5.02 | 0 |

| horizon | time_bucket | model | mae | rmse | r2 | mean_bias | mean_residual | median_ae | p90_ae | mean_actual | mean_pred | rows | provenance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | Morning peak | random_forest_v2 | 3.1582 | 4.1196 | 0.4375 | 0.3373 | -0.3373 | 2.6406 | 6.517 | 8.6569 | 8.9942 | 1848 | SIMULATED |
| 15m | Midday | random_forest_v2 | 2.3706 | 3.0957 | 0.3843 | 0.4129 | -0.4129 | 1.9088 | 4.9435 | 5.7018 | 6.1147 | 3696 | SIMULATED |
| 15m | Evening peak | random_forest_v2 | 3.3518 | 4.3684 | 0.4588 | 0.3521 | -0.3521 | 2.6943 | 6.9357 | 9.4275 | 9.7796 | 1848 | SIMULATED |
| 15m | Night/off-peak | random_forest_v2 | 2.5649 | 3.3709 | 0.4224 | 0.3228 | -0.3228 | 2.0047 | 5.305 | 6.5308 | 6.8536 | 1232 | SIMULATED |
| 30m | Morning peak | random_forest_v2 | 3.025 | 3.9515 | 0.4678 | 0.2691 | -0.2691 | 2.433 | 6.19 | 8.3193 | 8.5884 | 1848 | SIMULATED |
| 30m | Midday | random_forest_v2 | 2.4508 | 3.2167 | 0.4181 | 0.4437 | -0.4437 | 1.9749 | 5.1196 | 5.9237 | 6.3674 | 3696 | SIMULATED |
| 30m | Evening peak | random_forest_v2 | 3.3172 | 4.3056 | 0.4534 | 0.4054 | -0.4054 | 2.7306 | 6.7476 | 9.0314 | 9.4368 | 1848 | SIMULATED |
| 30m | Night/off-peak | random_forest_v2 | 2.5971 | 3.4582 | 0.4683 | 0.3297 | -0.3297 | 2.0673 | 5.2613 | 6.6834 | 7.0132 | 1232 | SIMULATED |
| 60m | Morning peak | random_forest_v2 | 2.9133 | 3.7984 | 0.4351 | 0.5312 | -0.5312 | 2.3196 | 5.9421 | 7.428 | 7.9593 | 1848 | SIMULATED |
| 60m | Midday | random_forest_v2 | 2.6285 | 3.4891 | 0.4494 | 0.4397 | -0.4397 | 2.0445 | 5.5751 | 6.4012 | 6.8409 | 3696 | SIMULATED |
| 60m | Evening peak | random_forest_v2 | 3.0636 | 4.0293 | 0.4569 | 0.4491 | -0.4491 | 2.4185 | 6.3204 | 8.0595 | 8.5086 | 1848 | SIMULATED |
| 60m | Night/off-peak | random_forest_v2 | 2.7001 | 3.5938 | 0.5436 | 0.4479 | -0.4479 | 2.1677 | 5.4755 | 6.9497 | 7.3976 | 1232 | SIMULATED |

## 5. Demand-Level Quantile Error & Surge Behaviour

Quantile ranges by horizon:
- **15m**: {'Low demand': '[0, 4]', 'Moderate demand': '(4, 6]', 'High demand': '(6, 10]', 'Very high demand': '(10, 45]'}
- **30m**: {'Low demand': '[0, 4]', 'Moderate demand': '(4, 6]', 'High demand': '(6, 10]', 'Very high demand': '(10, 45]'}
- **60m**: {'Low demand': '[0, 3]', 'Moderate demand': '(3, 6]', 'High demand': '(6, 9]', 'Very high demand': '(9, 45]'}

| horizon | demand_quantile | actual_range | model | mae | rmse | r2 | mean_bias | mean_residual | median_ae | p90_ae | mean_actual | mean_pred | rows | provenance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | Low demand | [0, 4] | random_forest_v2 | 2.7016 | 3.3532 | -7.4957 | 2.6404 | -2.6404 | 2.3971 | 5.4057 | 2.7145 | 5.3549 | 2946 | SIMULATED |
| 15m | Moderate demand | (4, 6] | random_forest_v2 | 1.9097 | 2.5083 | -24.206 | 1.0591 | -1.0591 | 1.5003 | 3.875 | 5.4804 | 6.5395 | 1734 | SIMULATED |
| 15m | High demand | (6, 10] | random_forest_v2 | 2.2123 | 2.8803 | -5.9422 | -0.2039 | 0.2039 | 1.776 | 4.5599 | 8.3418 | 8.1378 | 2171 | SIMULATED |
| 15m | Very high demand | (10, 45] | random_forest_v2 | 4.444 | 5.5189 | -0.4477 | -3.3698 | 3.3698 | 3.8534 | 8.5022 | 15.1889 | 11.8191 | 1773 | SIMULATED |
| 30m | Low demand | [0, 4] | random_forest_v2 | 2.676 | 3.3416 | -7.3536 | 2.6069 | -2.6069 | 2.3196 | 5.3523 | 2.7019 | 5.3088 | 2989 | SIMULATED |
| 30m | Moderate demand | (4, 6] | random_forest_v2 | 1.9578 | 2.5185 | -24.423 | 1.0504 | -1.0504 | 1.6582 | 3.7061 | 5.4774 | 6.5279 | 1728 | SIMULATED |
| 30m | High demand | (6, 10] | random_forest_v2 | 2.2066 | 2.8885 | -5.9851 | -0.1775 | 0.1775 | 1.7086 | 4.6616 | 8.3423 | 8.1648 | 2150 | SIMULATED |
| 30m | Very high demand | (10, 45] | random_forest_v2 | 4.4693 | 5.5344 | -0.4466 | -3.3766 | 3.3766 | 3.8265 | 8.4449 | 15.2049 | 11.8283 | 1757 | SIMULATED |
| 60m | Low demand | [0, 3] | random_forest_v2 | 2.8843 | 3.5092 | -13.3876 | 2.8697 | -2.8697 | 2.5001 | 5.6972 | 2.103 | 4.9727 | 2195 | SIMULATED |
| 60m | Moderate demand | (3, 6] | random_forest_v2 | 2.038 | 2.7341 | -10.3972 | 1.3225 | -1.3225 | 1.5592 | 4.2857 | 4.9585 | 6.2809 | 2649 | SIMULATED |
| 60m | High demand | (6, 9] | random_forest_v2 | 2.2073 | 2.9571 | -12.4815 | 0.0506 | -0.0506 | 1.7018 | 4.5498 | 7.9401 | 7.9906 | 1685 | SIMULATED |
| 60m | Very high demand | (9, 45] | random_forest_v2 | 4.123 | 5.1704 | -0.2495 | -2.8157 | 2.8157 | 3.565 | 8.0745 | 14.1823 | 11.3666 | 2095 | SIMULATED |

## 6. Residual & Zero-Demand Analysis

| horizon | residual_mean | residual_std | residual_median | residual_min | residual_max | residual_skew | corr_residual_vs_actual | zero_demand_rows | zero_demand_mean_pred | zero_demand_mae | zero_demand_mean_residual | raw_negative_predictions_clipped | raw_pred_min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15m | -0.3708 | 3.6495 | -0.7129 | -12.8914 | 26.7193 | 0.8045 | 0.6943 | 125 | 4.7379 | 4.7379 | -4.7379 | 0 | 1.9271 |
| 30m | -0.3818 | 3.6491 | -0.7017 | -12.9913 | 26.3621 | 0.7938 | 0.6907 | 130 | 4.6019 | 4.6019 | -4.6019 | 0 | 2.1239 |
| 60m | -0.4625 | 3.6632 | -0.7406 | -14.9503 | 26.6888 | 0.7207 | 0.674 | 144 | 4.4901 | 4.4901 | -4.4901 | 0 | 2.1059 |

- **Clipping**: Predictions were clipped via `np.clip(raw_pred, 0.0, None)`. Across all 3 horizons (`15m`, `30m`, `60m`), `0` raw Random Forest predictions were negative because tree leaves average non-negative training targets.
- **Zero-demand behaviour**: When `y_true == 0`, the model slightly overpredicts (`mean_pred > 0`, `mean_residual < 0`) due to tree-leaf averaging and regression toward the mean.
- **Demand-surge behaviour**: In `Very high demand` (Q4), `mean_residual` is strongly positive (`Actual > Predicted`) and `corr(Actual, Residual)` is strongly positive, confirming systematic **underprediction of passenger surges**.

## 7. Model Weaknesses & Recommended Improvements

1. **Surge Compression / Tail Underprediction**: Random Forest tree averaging and `max_depth=12, min_samples_leaf=2` compress extreme peaks (including special event days like `2026-09-19` with `1.6x` multiplier and Q4 surges).
2. **Calendar & Event Blindness**: No explicit `is_holiday` or `is_special_event` flag exists in the 21 features (`2026-09-25` in the test split is a simulated holiday with `0.55x` demand, causing overprediction).
3. **Constant Scheduled Headway**: `scheduled_headway_minutes` is `10.0` across all 4 dev routes, providing zero predictive signal.
4. **Recommended Next Steps (for future approved milestones)**: Add calendar/event indicators or stop-archetype interaction features; evaluate gradient boosting or quantile loss if surge recall is prioritized; keep all evaluations strictly on v2 chronological splits.

## 8. Generated Visualizations

- `day5_route_mae_comparison.png`
- `day5_time_of_day_error.png`
- `day5_actual_vs_predicted.png`
- `day5_residual_distribution.png`
- `day5_demand_quantile_error.png`
- `day5_bias_heatmap_route_hour.png`
