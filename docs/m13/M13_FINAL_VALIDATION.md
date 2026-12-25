# M13 final validation

Based on the user's local independent audit output (validate_m13.py):
- 246/246 historical protected file hashes passed; M11 23/23 and M12 51/51 checked in analytical generation.
- All national, supported primary city and separate proxy yearly/full-period metrics independently reproduced; 27 national, 432 primary city (405 supported), 27 proxy design records.
- 2015–2023 original source national series; all grid-cell yearly means, ratios, totals, threshold counts and frequency differences; sampled grid metrics independently checked in every year/season.
- Fixed ratio aggregation, sampled independent descriptive slope and sample SD, 11 original PNG decoding passed.
- Undefined primary Kochi and yearly OND P99 preserved. No quantile mapping.
- User supplied all eleven images for visual review. Four enhanced plots reviewed; figure 02 annotation and figure 05 blank-panel axis layouts corrected in finalization. The five final replacement PNGs were decoded; final visual confirmation of the two layout fixes is required.
- Original and reviewed figures preserved outside repo; no numerical tables changed. New OND 2018 contribution diagnostic is a derived table.
- Pandas float_precision deprecation warning was non-blocking; no dependency or scientific method changed.

Finalizer reverified all 246 baseline protected files before changing README.md and PROGRESS.md, the only intended tracked documentation changes. Original M8–M12 analytical outputs remain untouched. Raw untracked files not rehashed unless covered by historical manifests.

## 2018 OND local ratio instability: independently verified

The fixed all-nine-years-and-reference finite ratio support contains 4,334 of the 4,374 geographically complete cells. Forty complete cells lack a finite annual or pooled ratio for this metric; this is metric-specific availability, not altered geographical support. The 2018 area-weighted mean of local ratios is 1102.160677488550, while the ratio of national means is 0.578567 (rounded). They are mathematically distinct.

Cell 1380 at 21.00 N, 74.75 E has seasonal daily mean IPED rainfall 2.078876526e-08 mm/day, IMD 0.0967115111973 mm/day, local ratio 4,652,104.63382. Its contribution to the weighted mean is 1097.196300040127, or 99.5496% of the total. The top ten contributions sum to 1101.365582774002. The independent source recomputation confirms the saved arithmetic. Extremely small positive denominators make the local ratio unstable; no conclusion about whether the underlying rainfall observations are erroneous is warranted. No threshold, clipping, cell removal, imputation or scientific result alteration was introduced. Use the ratio of national means for regional magnitude alongside signed differences, event metrics and local diagnostics. The anomaly strongly affects local ratio variability and OLS slope maps, but is not a regional rainfall multiplier or a climate trend.

Final Figures 02, 07, 09 and 10 retain original values, showing both full-range and focused views where applicable; the maps' 98th percentile limits are display-only. Figure 05 explicitly labels the matched cell counts and fixes empty-panel axes. The original and review figures are preserved in a separate local backup, not committed. Complete numerical results remain unchanged. Independent saved-output numeric validation passed; the prior user-provided visual review checked all eleven figures; the two minor layout adjustments require final visual confirmation by the user.

