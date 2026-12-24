# M10 Date Alignment Validation

## Scientific methodology

- First-order conservative M9 outputs reused.
- Fixed complete-period spatial mask.
- Spherical cell-area weighted daily rainfall.
- Original dates retained.
- Explicit calendar-date lookups for all three lags.
- No wraparound or rainfall imputation.
- Identical temporal sample across all correlations.

## Spatial and temporal coverage

- Complete spatial cells: 4,374
- Ever-valid spatial cells: 4,417
- Cell retention: 99.0265%
- Spherical area retention: 99.0189%
- Daily series records: 3,287
- Common lag samples: 3,285
- Comparison period: 2015-01-02 to 2023-12-30.

## Pearson correlations

| Comparison | Pearson r | Valid pairs |
|---|---:|---:|
| IMD D vs IPED D-1 | 0.90527852 | 3285 |
| IMD D vs IPED D | 0.97636959 | 3285 |
| IMD D vs IPED D+1 | 0.90243312 | 3285 |

Highest numerical correlation: IPED D.
Same-day minus previous-day r: 0.07109107.
Same-day minus next-day r: 0.07393647.
Same-day margin over best adjacent lag: 0.07109107.

## Interpretation

Same-day correlation is numerically highest. This supports same-date temporal alignment on the fixed common geographical domain.

## Limitations

- Area retention refers to the overlapping ever-valid domain, not all geographical India.
- Nationally aggregated correlations may conceal regional differences in event timing.
- Seasonal cycles and serial dependence can increase correlations at adjacent lags.
- Correlation differences are descriptive; no formal statistical significance claim is made.
- Date-label agreement cannot independently prove identical physical rainfall accumulation windows.
- No original rainfall dates were changed.

## Implementation validation

- Synthetic year-boundary and leap-day checks: PASS.
- Synthetic lag-direction and missing-sample checks: PASS.
- Annual source calendars: PASS.
- Annual common-grid coordinates: PASS.
- Reconstructed spatial validity masks: PASS.
- Fixed-mask finite rainfall: PASS.
- Shared temporal comparison sample: PASS.
- M9 common-grid and documentation SHA-256 checks: PASS.

Historical pilot Git verification and milestone closure remain part of M10.6.
