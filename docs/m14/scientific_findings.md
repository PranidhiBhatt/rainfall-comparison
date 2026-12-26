# M14 independent evaluation — validated scientific findings

All numbers below are computed from the held-out 2021–2023 evaluation. The annual mappings were frozen using only 2015–2020. No method selection on evaluation scores.

Primary city results exclude separate nearby-cell Kochi proxy. Primary Kochi is unavailable.

## Event-frequency absolute error and F1

Equal-city means on matched finite before/after support. Frequency error is mean absolute percentage-point error; F1 is a unitless score. Undefined city comparisons are not treated as zero.

| Season | Metric | Defined cities | Original | Corrected | Improved | Deteriorated | Unchanged |
|---|---|---:|---:|---:|---:|---:|---:|
| JJAS | Absolute frequency error 2.5 mm | 15 | 11.8215 | 6.9217 | 9 | 6 | 0 |
| JJAS | Absolute frequency error 10 mm | 15 | 5.7923 | 4.7723 | 10 | 4 | 1 |
| JJAS | Absolute frequency error 25 mm | 15 | 4.8087 | 3.5519 | 10 | 4 | 1 |
| JJAS | Absolute frequency error 65 mm | 15 | 1.7851 | 0.7104 | 11 | 1 | 3 |
| JJAS | F1 10 mm | 15 | 0.7082 | 0.7178 | 6 | 8 | 1 |
| JJAS | F1 25 mm | 15 | 0.5115 | 0.5234 | 8 | 5 | 2 |
| OND | Absolute frequency error 2.5 mm | 15 | 3.7440 | 1.6667 | 10 | 2 | 3 |
| OND | Absolute frequency error 10 mm | 15 | 1.7150 | 1.1111 | 7 | 2 | 6 |
| OND | Absolute frequency error 25 mm | 15 | 1.3768 | 0.7005 | 5 | 2 | 8 |
| OND | Absolute frequency error 65 mm | 15 | 0.3623 | 0.0242 | 3 | 0 | 12 |
| OND | F1 10 mm | 15 | 0.6937 | 0.7299 | 7 | 2 | 6 |
| OND | F1 25 mm | 14 | 0.3723 | 0.4272 | 4 | 0 | 10 |
| annual | Absolute frequency error 2.5 mm | 15 | 6.1796 | 3.0137 | 10 | 5 | 0 |
| annual | Absolute frequency error 10 mm | 15 | 2.2770 | 2.0152 | 9 | 5 | 1 |
| annual | Absolute frequency error 25 mm | 15 | 2.0578 | 1.4247 | 10 | 4 | 1 |
| annual | Absolute frequency error 65 mm | 15 | 0.6941 | 0.2374 | 11 | 1 | 3 |
| annual | F1 10 mm | 15 | 0.7094 | 0.7276 | 8 | 6 | 1 |
| annual | F1 25 mm | 15 | 0.5180 | 0.5575 | 10 | 4 | 1 |

## Other performance and tail diagnostics

| Season | Metric | Defined cities | Original mean | Corrected mean | Improved | Deteriorated | Unchanged |
|---|---|---:|---:|---:|---:|---:|---:|
| JJAS | hit_rate_10 | 15 | 0.8335 | 0.7920 | 3 | 10 | 2 |
| JJAS | far_10 | 15 | 0.3593 | 0.3295 | 11 | 3 | 1 |
| JJAS | hit_rate_25 | 14 | 0.8315 | 0.7517 | 1 | 6 | 7 |
| JJAS | far_25 | 15 | 0.5952 | 0.5471 | 10 | 3 | 2 |
| JJAS | mean_bias | 15 | 1.8843 | 0.9835 | 10 | 5 | 0 |
| JJAS | mae | 15 | 4.9337 | 3.7875 | 13 | 2 | 0 |
| JJAS | rmse | 15 | 9.6367 | 6.8390 | 11 | 4 | 0 |
| JJAS | pearson | 15 | 0.8314 | 0.8371 | 8 | 7 | 0 |
| JJAS | spearman | 15 | 0.8317 | 0.8317 | 0 | 0 | 15 |
| JJAS | p95_diff | 15 | 24.9972 | 10.5215 | 13 | 2 | 0 |
| JJAS | p99_diff | 13 | 35.9716 | 11.8947 | 10 | 3 | 0 |
| JJAS | cdf_ks_distance | 15 | 0.3778 | 0.3246 | 12 | 2 | 1 |
| OND | hit_rate_10 | 15 | 0.9466 | 0.9431 | 2 | 2 | 11 |
| OND | far_10 | 15 | 0.4235 | 0.3823 | 7 | 1 | 7 |
| OND | hit_rate_25 | 9 | 0.9630 | 0.9491 | 0 | 1 | 8 |
| OND | far_25 | 14 | 0.6925 | 0.6405 | 4 | 0 | 10 |
| OND | mean_bias | 15 | -0.1038 | -0.4749 | 7 | 8 | 0 |
| OND | mae | 15 | 1.8473 | 1.3524 | 12 | 3 | 0 |
| OND | rmse | 15 | 4.1730 | 2.5376 | 12 | 3 | 0 |
| OND | pearson | 15 | 0.8835 | 0.8948 | 10 | 5 | 0 |
| OND | spearman | 15 | 0.4875 | 0.4875 | 0 | 0 | 15 |
| OND | p95_diff | 4 | 44.2855 | 23.1986 | 3 | 1 | 0 |
| OND | p99_diff | 1 | 111.8488 | 12.5877 | 1 | 0 | 0 |
| OND | cdf_ks_distance | 15 | 0.8773 | 0.8553 | 10 | 1 | 4 |
| annual | hit_rate_10 | 15 | 0.8388 | 0.8094 | 3 | 10 | 2 |
| annual | far_10 | 15 | 0.3676 | 0.3280 | 11 | 3 | 1 |
| annual | hit_rate_25 | 15 | 0.8530 | 0.7812 | 1 | 7 | 7 |
| annual | far_25 | 15 | 0.5998 | 0.5297 | 11 | 3 | 1 |
| annual | mean_bias | 15 | 0.2462 | -0.1134 | 8 | 7 | 0 |
| annual | mae | 15 | 2.6312 | 2.0901 | 13 | 2 | 0 |
| annual | rmse | 15 | 6.3722 | 4.3939 | 10 | 5 | 0 |
| annual | pearson | 15 | 0.8656 | 0.8722 | 9 | 6 | 0 |
| annual | spearman | 15 | 0.7317 | 0.7317 | 0 | 0 | 15 |
| annual | p95_diff | 15 | 27.5615 | 10.9037 | 13 | 2 | 0 |
| annual | p99_diff | 15 | 38.4995 | 9.8890 | 11 | 4 | 0 |
| annual | cdf_ks_distance | 15 | 0.7153 | 0.6803 | 13 | 1 | 1 |

Primary annual tail extrapolations: 2.
See per-city diagnostics for occurrence, tails, and unavailable metrics.

## Separate Kochi exploratory proxy
Nearby grid-cell proxy at 10.00 N, 76.50 E; not municipal Kochi rainfall. No proxy values enter primary summaries.

| Season | Metric | Original | Corrected | Classification |
|---|---|---:|---:|---|
| JJAS | freq_diff_2p5 | -5.4645 | -7.1038 | deteriorated |
| JJAS | freq_diff_10 | 5.7377 | 0.5464 | improved |
| JJAS | freq_diff_25 | 12.0219 | 4.6448 | improved |
| JJAS | freq_diff_65 | 3.2787 | 0.5464 | improved |
| JJAS | f1_10 | 0.8696 | 0.8643 | deteriorated |
| JJAS | f1_25 | 0.6212 | 0.7048 | improved |
| OND | freq_diff_2p5 | -5.0725 | -7.6087 | deteriorated |
| OND | freq_diff_10 | 7.2464 | 4.7101 | improved |
| OND | freq_diff_25 | 9.4203 | 6.1594 | improved |
| OND | freq_diff_65 | 1.0870 | 0.3623 | improved |
| OND | f1_10 | 0.7500 | 0.7597 | improved |
| OND | f1_25 | 0.4000 | 0.4878 | improved |
| annual | freq_diff_2p5 | -3.3790 | -5.2055 | deteriorated |
| annual | freq_diff_10 | 6.5753 | 2.9224 | improved |
| annual | freq_diff_25 | 8.5845 | 3.8356 | improved |
| annual | freq_diff_65 | 1.8265 | 0.5479 | improved |
| annual | f1_10 | 0.7923 | 0.7992 | improved |
| annual | f1_25 | 0.5391 | 0.6292 | improved |

## Interpretation limits

A reduction in distributional error does not establish better event timing or independent accuracy. The mapping changes intensities and threshold classifications, not original dates; ties may change rank association. Exact IMD zero days cannot become wet. Annual calibration can leave seasonal residuals; upper-tail extrapolation is an assumed rule. IPED is the designated reference, not independent observational truth. Accumulation-window equivalence and historical boundary equivalence remain unverified. Complete-period spatial support is inherited from M12, so this is a retrospective held-out temporal evaluation on fixed support. Generalization beyond 2023 has not been demonstrated. No significance or causal claim. Independent saved-output verification passed; see M14_FINAL_VALIDATION.md. The results and limitations above are final for this milestone.

## Final scientific interpretation

Across the 15 supported primary cities, all twelve season/threshold equal-city
mean absolute frequency errors decreased. Annual MAE decreased from
2.6312 to 2.0901 mm (20.56%) and RMSE from 6.3722 to 4.3939 mm (31.05%).
All six season/threshold mean F1 scores increased, with 14 defined cities
for OND 25 mm F1 and 15 for the other comparisons. Annual F1 at 10 and 25 mm
increased by 0.0182 and 0.0395 respectively. Annual hit rates decreased at
both thresholds while false-alarm ratios decreased, demonstrating a detection
trade-off. Equal-city means are not pooled city-day or national statistics.

Annual CDF distance decreased from 0.7153 to 0.6803 but remained substantial:
zero-preserving mapping cannot eliminate the observed exact-zero/low-rainfall
occurrence mismatch. All 15 supported cities retained their Spearman
correlations in all three seasons. Annual P95 and P99 signed differences
decreased toward zero on average, but OND P99 matched support is only one city;
no broad OND tail conclusion is warranted. Only two primary evaluation
observations used upper-tail extrapolation; the separate proxy used none.
The separate Kochi proxy showed lower absolute frequency errors at 10, 25
and 65 mm, but larger wet-day frequency error at 2.5 mm in all three periods.

Quantile mapping is therefore a candidate distributional harmonization for
later IMD rainfall, not proof of improved temporal identification, forecast
accuracy, or performance outside the independently evaluated 2021–2023 interval.
No evaluation-derived retuning, new calibration or additional method selection
was performed. The only post-audit output revision is the reviewed proxy figure.
