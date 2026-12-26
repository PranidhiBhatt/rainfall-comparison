# Final assignment traceability matrix

All requirements are addressed within the approved scope. A limitation does not become verified evidence merely because the owner authorized closure.

| Requirement | Milestone | Evidence | Status / qualification |
|---|---|---|---|
| 2020 pilot and algorithm selection | M1–M8 | Historical 2020 outputs, pilot report | Complete; preserved |
| Common-grid area-mean aggregation 2015–2023 | M9 | docs/m9; 3,287 daily dates; 14,509,312 paired cell-days | Complete |
| D-1, D, D+1 date alignment | M10 | docs/m10; same-day Pearson 0.97636959 | Complete; physical window equivalence unverified |
| Grid-level seasonal/annual rainfall, occurrence, extremes and event metrics | M11 | docs/m11; 4,413 eligible cells per period | Complete |
| Statistical tables for 16 cities | M12 | docs/m12; 15 primary supported cities | Complete with approved municipal footprint substitution; primary Kochi unavailable, nearby-cell proxy separate; reduced footprints retained |
| Top-20 wettest dates, overlap and intensity | M12 | docs/m12; equal-city mean overlap 60% | Complete for supported primary cities; separate proxy |
| Yearly rainfall ratios, event counts and drift | M13 | docs/m13; fixed 4,374 cells; descriptive slopes | Complete; OND 2018 denominator anomaly documented |
| City-specific quantile mapping | M14 | docs/m14; 2015–2020 fit, 2021–2023 evaluation | Complete; 15 primary mappings and one separate proxy; no leakage |
| July 2025 real-time versus final IMD comparison and sensitivity | M15 | docs/m15; results/m15; independent audit | Complete with accepted vintage/window limitation; no independent 2025 IPED accuracy test |
| Integrated research report, reproducibility and closure | M15 | reports; docs/m15/M15_COMPLETION_REPORT.md | Report approved; closure conditional on successful commit/tag/push |

Scientific open questions remain explicitly documented; administrative completion is 15/15 milestones after verifiable Git closure.
