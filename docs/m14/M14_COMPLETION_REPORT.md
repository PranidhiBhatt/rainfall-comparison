# M14 Completion Report — Quantile Mapping and Independent Test-Period Evaluation

## Scope and status
M14.1–M14.6 scientific implementation, independent verification and visual
review complete. Git checkpoint to be created after successful finalization.
Master Project Plan v2.0; M15 not started.

## Method
One deterministic zero-preserving empirical annual IMD-to-IPED quantile
mapping per supported city. Fit on 2015–2020 only (2,192 calendar days);
freeze before applying to the independent 2021–2023 IMD-only series
(1,095 calendar days); score against evaluation IPED only after correction.
Midpoint plotting positions, average tied ranks, piecewise-linear interpolation,
origin anchor, unit-slope additive upper-tail extrapolation, minimum 20 positive
calibration observations in each dataset. No stochastic wet-day adjustment,
missing-value imputation, split changes, or evaluation tuning.
Original M12 complete-period footprints retained, including reduced Mumbai,
Chennai and Surat; Kochi primary unavailable. Nearby grid-cell proxy at
10.00 N, 76.50 E is separate and never included in primary city summaries.

## Inventory
- Primary calibration: 35,072 design rows, 32,880 paired observations.
- Primary evaluation: 17,520 design rows, 16,425 paired observations.
- Fifteen fitted primary city models; one fitted separate Kochi proxy model.
- Separate proxy: 2,192 calibration and 1,095 evaluation records.
- 48 primary city-season combinations, 45 supported; 96 variant rows.
- Three separate proxy city-season combinations, six variant rows.
- 66 result files including ten primary and two separate proxy figures.

## Primary independent results
Equal-city matched finite before/after means, not pooled or national averages.
Frequency error units are percentage points; F1 is unitless.

| Season | F1 at 10 mm (raw → mapped) | F1 at 25 mm (raw → mapped) |
|---|---:|---:|
| JJAS | 0.7082 → 0.7178 | 0.5115 → 0.5234 |
| OND | 0.6937 → 0.7299 | 0.3723 → 0.4272 |
| Annual | 0.7094 → 0.7276 | 0.5180 → 0.5575 |

OND 25 mm F1 uses 14 defined paired cities; all other rows use 15.

| Annual event threshold (mm) | Original absolute frequency error (pp) | Mapped absolute frequency error (pp) |
|---|---:|---:|
| 2.5 | 6.1796 | 3.0137 |
| 10 | 2.2770 | 2.0152 |
| 25 | 2.0578 | 1.4247 |
| 65 | 0.6941 | 0.2374 |

All 12 season/threshold mean absolute frequency errors and all six mean F1
values improved. Annual MAE 2.6312 → 2.0901 mm; RMSE 6.3722 → 4.3939 mm.
Annual mean signed bias +0.2462 → -0.1134 mm/day.
Annual Pearson 0.8656 → 0.8722; Spearman 0.7317 unchanged, consistent with
unchanged ranks. Annual hit rates at 10 and 25 mm decreased from 0.8388
to 0.8094 and 0.8530 to 0.7812 respectively; FAR decreased from 0.3676 to
0.3280 and 0.5998 to 0.5297. Some city/season metrics deteriorated.
Annual P95 signed difference 27.5615 → 10.9037 mm, P99 38.4995 → 9.8890 mm.
OND P99 has only one matched city. Annual CDF distance 0.7153 → 0.6803,
so substantial distribution mismatch remains. Two primary tail-extrapolated
observations; none in separate proxy. See scientific_findings.md for all
seasonal and proxy results and city improvement counts.

## Validation
Independent saved-output audit passed on the local real-data project:
286 historical hashes, 66 generated hashes, source/script provenance,
independent mapping and metric reconstruction, calibration/evaluation
date separation, nonnumeric held-out IPED perturbation and exact model/
correction-hash reproduction, twelve PNG decoding. All twelve visuals
reviewed. One corrected proxy figure published after review with original
archived externally and both hashes recorded; 65 other result hashes unchanged.
Only README.md and PROGRESS.md authorized historical documentation edits.
See M14_FINAL_VALIDATION.md, statistical_validation.md and visual_revision.json.

## Scientific limitations
IPED is a reference dataset, not independent truth. Improved marginal
distributions do not demonstrate improved timing or prediction accuracy.
Zero-preserving mapping cannot create rainfall on exact-zero IMD days;
annual calibration leaves season-dependent residuals. Tail extrapolation
is assumed, not a fitted extreme-value model. Reduced footprints and
pre-established complete-period support remain caveats. Physical accumulation
window equivalence and independent accuracy remain unverified. No claim of
statistical significance, causality or generalization beyond 2023.

## Deliverables and next milestone
scripts/quantile_mapping.py, scripts/validate_m14.py, scripts/finalize_m14.py;
results/m14 and docs/m14. Target Git checkpoint: m14-complete.
Milestones: 14/15 (93.33%) upon Git closure. Next M15 — Real-Time vs Final
IMD Comparison and Final Integrated Research Report; not started.
