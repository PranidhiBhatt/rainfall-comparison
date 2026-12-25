# M12 Completion Report

## Status
M12 city-level analytical generation and saved-output numerical verification COMPLETE.
Scientific visual review complete. Git closure checkpoint: m12-complete.

## Scope and methodology

- 2015–2023 inclusive, 3,287 dates, no date shift; M9/M10/M11 unchanged.
- 16 municipal boundary proxies: 13 unchanged SBM, Jabalpur validated make_valid repair, 74 Kochi and 60 Guwahati wards dissolved using documented exact union procedures.
- Positive-area native IPED-cell municipal intersection; selected native centres mapped to unique IMD cells; fixed complete-period paired support; spherical area weights.
- 12 primary cities retain all mapped target cells; Mumbai, Chennai and Surat retain reduced area. Kochi primary footprint unavailable.
- 48 primary city-season rows; 45 supported, three Kochi rows NaN. 52,592 daily records include 3,287 unavailable Kochi rows; 49,305 primary paired city-days.
- Secondary Kochi proxy strictly separate; not included in equal-city summaries.

## Spatial support

| City | Mapped cells | Retained cells | Retained area (%) | Primary status |
|---|---:|---:|---:|---|
| Mumbai | 4 | 2 | 50.0000 | reduced_mapped_footprint |
| Kochi | 1 | 0 | 0.0000 | unavailable_no_complete_common_cell |
| Chennai | 3 | 1 | 33.3446 | reduced_mapped_footprint |
| Surat | 4 | 3 | 74.9789 | reduced_mapped_footprint |
| Bhopal | 3 | 3 | 100.0000 | full_mapped_footprint |
| Jabalpur | 4 | 4 | 100.0000 | full_mapped_footprint |
| Ahmedabad | 3 | 3 | 100.0000 | full_mapped_footprint |
| Rajkot | 2 | 2 | 100.0000 | full_mapped_footprint |
| Indore | 4 | 4 | 100.0000 | full_mapped_footprint |
| Raipur | 2 | 2 | 100.0000 | full_mapped_footprint |
| Vadodara | 4 | 4 | 100.0000 | full_mapped_footprint |
| Kanpur | 3 | 3 | 100.0000 | full_mapped_footprint |
| Nagpur | 4 | 4 | 100.0000 | full_mapped_footprint |
| Nashik | 2 | 2 | 100.0000 | full_mapped_footprint |
| Guwahati | 6 | 6 | 100.0000 | full_mapped_footprint |
| Agra | 2 | 2 | 100.0000 | full_mapped_footprint |

Retention refers to spherical area of mapped full target cells, not fraction of the municipal polygon.

## Equal-city seasonal summary (15 supported cities)

| Season | IMD/IPED mean ratio | Mean Pearson | Mean Spearman | IMD wetter cities |
|---|---:|---:|---:|---:|
| JJAS | 1.133872 | 0.838998 | 0.827356 | 13 / 15 |
| OND | 0.695552 | 0.839281 | 0.439470 | 2 / 15 |
| annual | 1.009579 | 0.867055 | 0.704245 | 7 / 15 |

## JJAS comparison with preliminary 16-city evaluation

- Equal-city Pearson: 0.838998 versus preliminary 0.80.
- Equal-city mean ratio: 1.133872 versus preliminary 1.18.
- Equal-city mean relative frequency change at >=25 mm: 144.582175% on 15 defined cities versus preliminary ~50%.
- Relative frequency change is distinct from percentage-point frequency difference. The preliminary footprints, weighting and denominator convention are undocumented; no strict replication is claimed.
- M11 area-weighted grid metrics are not equal-city aggregate statistics; JJAS IMD wetter and OND IPED wetter are broad tendencies, not universal city results.

## Top-20 daily extremes, full 2015–2023

- Primary 15-city mean overlap: 60.00% (12.00/20 dates).
- IMD matched-event mean exceeds IPED in 14 supported cities.
| City | Shared dates | Overlap (%) | Matched mean IPED (mm) | Matched mean IMD (mm) | IMD minus IPED (mm) |
|---|---:|---:|---:|---:|---:|
| Mumbai | 11 | 55.0 | 153.452 | 201.156 | 47.704 |
| Kochi | N/A | N/A | N/A | N/A | N/A |
| Chennai | 14 | 70.0 | 63.505 | 169.721 | 106.216 |
| Surat | 11 | 55.0 | 94.753 | 106.288 | 11.535 |
| Bhopal | 13 | 65.0 | 61.967 | 125.134 | 63.167 |
| Jabalpur | 10 | 50.0 | 43.563 | 90.993 | 47.430 |
| Ahmedabad | 14 | 70.0 | 61.470 | 77.412 | 15.941 |
| Rajkot | 15 | 75.0 | 89.763 | 116.888 | 27.125 |
| Indore | 15 | 75.0 | 87.731 | 89.337 | 1.606 |
| Raipur | 11 | 55.0 | 64.257 | 99.732 | 35.476 |
| Vadodara | 12 | 60.0 | 66.834 | 67.204 | 0.370 |
| Kanpur | 12 | 60.0 | 41.646 | 64.442 | 22.795 |
| Nagpur | 12 | 60.0 | 82.212 | 90.580 | 8.369 |
| Nashik | 10 | 50.0 | 74.320 | 76.346 | 2.026 |
| Guwahati | 11 | 55.0 | 64.389 | 53.324 | -11.065 |
| Agra | 9 | 45.0 | 33.570 | 73.138 | 39.568 |

## Separate Kochi exploratory proxy

- Grid centre 10.00 N, 76.50 E; 23.451 km from municipal centroid; nearest of 3 complete candidates within 50 km.
- Full-record proxy overlap: 10/20 (50.0%).
| Season | IMD/IPED ratio | Pearson | Spearman |
|---|---:|---:|---:|
| JJAS | 1.205882 | 0.919808 | 0.925589 |
| OND | 1.354678 | 0.817950 | 0.878730 |
| annual | 1.277113 | 0.893910 | 0.901670 |

This cell is outside Kochi's mapped municipal footprint and is not a substitute for city-level evidence.

## Validation

- Protected M9/M10/M11 file checksums reverified: 51 files; original M11 protected 23/23 pass.
- Recomputed source daily series, footprints, paired masks, fixed support, saved metrics, contingency identities, top-20 dates and ranks, proxy nearest-cell selection and benchmark calculations: PASS.
- Ten local PNG files decoded successfully. Original figures visually reviewed; corrected percentile figure re-reviewed with aligned city rows and clear N/A labels.
- No missing observation was imputed as zero.

## Limitations

- Boundary editions vary; original preliminary footprints unavailable. Positive-area native cell intersection and full target-cell mapping can extend beyond municipalities.
- Reduced support is not full municipality coverage. No primary Kochi metrics can be estimated from the M9 common-grid inputs.
- Proxy is exploratory, not comparable to original municipality results. Physical accumulation windows are not independently established.
- No independent truth, significance or causal attribution claim. Guwahati licence-label conflict should be clarified before redistribution of derived geometry.
- Boundary geometry and the municipal footprint figure remain local pending clarification of redistribution permissions.
