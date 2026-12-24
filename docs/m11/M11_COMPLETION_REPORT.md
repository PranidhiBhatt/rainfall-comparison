# M11 Completion Report

## Status

COMPLETE - Grid-Level Seasonal Statistical Analysis.
Git checkpoint creation pending.

## Study Scope

- Study period: 2015-2023 inclusive.
- Target resolution: 0.25 degree.
- Grid dimensions: 121 x 117.
- Seasons: JJAS, OND and annual.
- M9 conservative regridding outputs reused.
- M10 temporal adjustment: zero days.

## Approved Methodology

- Season-specific paired validity.
- Minimum paired coverage: 90 percent.
- Wet-day threshold: >= 2.5 mm.
- Minimum wet-day samples: P95 = 20, P99 = 100.
- Event thresholds: 2.5, 10, 25 and 65 mm.
- Frequency denominator: paired-valid seasonal days.
- Frequency difference: IMD minus IPED, percentage points.
- Rainfall ratio: IMD divided by IPED.
- Spearman correlation: average ranks for ties.
- Event agreement reference: IPED.
- Undefined statistics retained as NaN.
- Spherical area-weighted spatial summaries.

## Spatial Coverage

| Metric | Result |
|---|---:|
| Total calendar days | 3287 |
| Common ever-valid cells | 4417 |
| Eligible cells per season | 4413 |
| M10 complete-period cells | 4374 |
| Additional eligible cells | 39 |
| Eligible spherical area retention (%) | 99.90893384 |
| JJAS eligible paired cell-days | 4845474 |
| OND eligible paired cell-days | 3653925 |
| Annual eligible paired cell-days | 14505492 |

## Mean Rainfall and Correlations

| Metric | JJAS | OND | Annual |
|---|---:|---:|---:|
| IPED mean (mm/day) | 6.372461 | 1.767194 | 3.336341 |
| IMD mean (mm/day) | 6.833114 | 1.241667 | 3.031033 |
| Mean grid-cell IMD/IPED ratio | 1.085694 | 0.633119 | 0.920418 |
| Pearson | 0.683973 | 0.711815 | 0.721630 |
| Spearman | 0.696949 | 0.422488 | 0.624818 |

All five statistical fields are defined for 4413 cells
in each season.

The mean grid-cell rainfall ratio is distinct from
the ratio of spatially aggregated mean rainfall.

## Event Frequency Differences

Values are IMD minus IPED in percentage points.

| Threshold (mm) | JJAS | OND | Annual |
|---|---:|---:|---:|
| 2.5 | -13.798783 | -7.775053 | -10.032637 |
| 10 | 1.777888 | 0.879788 | 0.964581 |
| 25 | 2.755241 | 0.693690 | 1.209603 |
| 65 | 0.686545 | 0.132338 | 0.276079 |

## Wet-Day Extremes

Area-weighted grid-cell percentiles evaluated on matched
finite spatial support for each percentile comparison.

| Season | IPED P95 | IMD P95 | P95 cells | IPED P99 | IMD P99 | P99 cells |
|---|---:|---:|---:|---:|---:|---:|
| JJAS | 32.5995 | 51.5405 | 4413 | 57.4565 | 89.6472 | 4262 |
| OND | 23.1333 | 43.6457 | 3343 | 41.5075 | 82.2837 | 789 |
| Annual | 30.0105 | 49.9569 | 4413 | 54.1713 | 87.9415 | 4323 |

Units: mm.

OND P99 has restricted geographical support because
of the approved minimum wet-day sample requirements.

## Event Agreement

| Threshold (mm) | Metric | JJAS | OND | Annual |
|---|---|---:|---:|---:|
| 10 | Hit rate | 0.671101 | 0.683709 | 0.678309 |
| 10 | FAR | 0.438055 | 0.522187 | 0.453459 |
| 10 | F1 | 0.586194 | 0.522587 | 0.581081 |
| 25 | Hit rate | 0.645499 | 0.681298 | 0.659044 |
| 25 | FAR | 0.653219 | 0.686660 | 0.659063 |
| 25 | F1 | 0.403549 | 0.352987 | 0.405860 |

These are area-weighted means of individual grid-cell
statistics. Valid geographical support can differ by
metric. They are not national pooled event statistics.

Undefined statistic counts and finite sample counts
are retained in seasonal_summary.csv.

## Scientific Findings

- IMD is wetter on average during JJAS.
- IPED is wetter during OND and on an annual basis.
- IPED has more frequent rainfall at the 2.5 mm threshold.
- IMD has higher event frequencies at 10, 25 and 65 mm.
- IMD has higher matched-support wet-day P95 and P99.
- Event agreement deteriorates at the 25 mm threshold.
- OND Spearman correlation is substantially lower than Pearson.
- Spatial differences vary considerably by region and season.
- JJAS IMD frequency at 25 mm is approximately 54.6 percent
  higher relative to IPED over the grid analysis domain.

These observations support the need for season-specific
and location-specific statistical evaluation.

## Validation

- Synthetic statistical tests: PASS.
- Annual input calendar and grid validation: PASS.
- M9 reconstructed common masks: PASS.
- M10 spherical area baseline: PASS.
- Event contingency identities: PASS.
- Protected M9/M10 file checksums: 23/23 PASS.
- Historical tracked Git baseline: unchanged.
- Final saved JJAS dataset validation: PASS.
- Final saved OND dataset validation: PASS.
- Final saved annual dataset validation: PASS.
- Five representative scientific figures visually reviewed.

## Deliverables

- scripts/analyze_grid_seasonal.py
- Three seasonal statistical NetCDF datasets.
- 129 scientific statistical fields.
- Seven CSV statistical tables.
- Eleven multi-panel scientific figures.
- docs/m11/methodology.md
- docs/m11/statistical_validation.md
- docs/m11/protected_input_sha256.json

## Scientific Limitations

- IPED is the designated event reference, not independent truth.
- Different physical accumulation windows remain possible.
- Spatially averaged grid metrics are not pooled national metrics.
- Wet-day P99 estimates can be unstable near 100 wet samples.
- OND extreme statistics have restricted spatial coverage.
- Event agreement may be unstable where events are rare.
- No formal causal or statistical significance claim is made.
- Historical untracked pilot datasets were not rehashed against
  the original M8 backup.
- Plot silhouettes represent the valid data footprint, not
  authoritative political boundaries.

## Project Progress

- Completed milestones after Git closure: 11/15.
- Overall milestone progress: 73.33 percent.
- Next milestone: M12 - City-Level Analysis and Extreme Events.
- M12 implementation has not started.
