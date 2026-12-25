# M13 Completion Report — Interannual Stability and Drift

## Status
Analytical execution and independent numerical validation complete. Scientific visual review of eleven figures complete, with final minor layout corrections prepared for user confirmation. Git closure: create m13-complete after confirmation. M14 not started.

## Method
2015–2023, 3,287 calendar days, original dates, fixed 4,374 complete common-grid cells, spherical area weights. JJAS, OND, annual. Reused M11 statistics and validated M12 daily rainfall; no additional sources, raw data changes or boundary reconstruction. Separate national aggregate, area-weighted local statistics and equal-city comparisons. Metric-specific finite support clearly labelled. 27 national records; 118,098 grid year-season records; 432 primary city records, 405 supported; 27 separate Kochi proxy records. Primary Kochi unavailable; Mumbai, Chennai and Surat retain reduced footprints. Cumulative rainfall requires complete calendar coverage. Wet-day threshold 2.5 mm, P95 >=20 wet days, P99 >=100, linear interpolation. Event frequencies at 2.5/10/25/65 mm; event agreement at 10/25 mm, IPED reference. OLS descriptive slopes require all nine defined years; no formal significance testing.

## National results on fixed domain
| Season | Full-period IMD/IPED | Yearly min | Yearly max | OLS slope/year |
|---|---:|---:|---:|---:|
| JJAS | 1.073199 | 1.001266 | 1.197257 | +0.016096 |
| OND | 0.703403 | 0.570951 | 0.919167 | -0.015205 |
| Annual | 0.908739 | 0.826841 | 0.958181 | -0.006497 |

JJAS IMD wetter in all nine years; OND and annual IMD drier in all nine years. Bias magnitude varies: annual 2023 deficit approximately 17.32%. Grid area-weighted ratios using fixed metric-defined supports (full-period): JJAS 1.086781, OND 0.635667, annual 0.920907. Equal-city full-period ratios: 1.133872, 0.695552, 1.009579 respectively. These aggregations differ; M11 used 4,413 seasonal eligible cells and cannot be directly equated with M13.

Plots show fewer IMD wet-day events, generally higher intense-event occurrence and higher matched P95; higher event thresholds exhibit lower agreement. OND yearly P99 is always undefined by the 100-day minimum; JJAS P99 has no all-nine-years fixed matched grid support. Spatial ratio variation is not uniform.

## 2018 OND local ratio instability: independently verified

The fixed all-nine-years-and-reference finite ratio support contains 4,334 of the 4,374 geographically complete cells. Forty complete cells lack a finite annual or pooled ratio for this metric; this is metric-specific availability, not altered geographical support. The 2018 area-weighted mean of local ratios is 1102.160677488550, while the ratio of national means is 0.578567 (rounded). They are mathematically distinct.

Cell 1380 at 21.00 N, 74.75 E has seasonal daily mean IPED rainfall 2.078876526e-08 mm/day, IMD 0.0967115111973 mm/day, local ratio 4,652,104.63382. Its contribution to the weighted mean is 1097.196300040127, or 99.5496% of the total. The top ten contributions sum to 1101.365582774002. The independent source recomputation confirms the saved arithmetic. Extremely small positive denominators make the local ratio unstable; no conclusion about whether the underlying rainfall observations are erroneous is warranted. No threshold, clipping, cell removal, imputation or scientific result alteration was introduced. Use the ratio of national means for regional magnitude alongside signed differences, event metrics and local diagnostics. The anomaly strongly affects local ratio variability and OLS slope maps, but is not a regional rainfall multiplier or a climate trend.

Final Figures 02, 07, 09 and 10 retain original values, showing both full-range and focused views where applicable; the maps' 98th percentile limits are display-only. Figure 05 explicitly labels the matched cell counts and fixes empty-panel axes. The original and review figures are preserved in a separate local backup, not committed. Complete numerical results remain unchanged. Independent saved-output numeric validation passed; the prior user-provided visual review checked all eleven figures; the two minor layout adjustments require final visual confirmation by the user.


## Validation and limitations
See M13_FINAL_VALIDATION.md and statistical_validation.md. User's independent saved-output audit passed. Descriptive nine-year slopes do not establish trend significance, climate change, station-network changes or causality. Rainfall climatology changes across years; accumulation-window equivalence and independent accuracy remain unverified. City footprint caveats from M12 remain. Raw data and geometry redistribution restrictions unchanged.

## M14 implications
Use the pre-established 2015–2020 calibration and 2021–2023 evaluation periods. No tuning, split selection, quantile mapping or held-out model evaluation performed in M13. Temporal and geographical variability motivates independent evaluation but does not guarantee successful correction.

## Deliverables
scripts/analyze_interannual.py, scripts/validate_m13.py, scripts/m13_review_figures.py, scripts/finalize_m13.py; results/m13 national/grid/city/secondary proxy statistics, stability outputs, 11 scientific figures and the OND ratio contribution diagnostic; docs/m13 methodology, protected hashes, findings, statistical validation, final validation and completion report.
