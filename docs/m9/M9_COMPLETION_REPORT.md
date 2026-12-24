# M9 Completion Report

## Status

COMPLETE - Multi-Year Data Acquisition and Common-Grid Preparation.

## Scope

- Study period: 2015-01-01 to 2023-12-31
- IPED source resolution: 0.1 degree
- IMD target resolution: 0.25 degree
- Regridding: First-order spherical conservative
- Original 2020 pilot preserved

## Scientific Results

| Metric | Result |
|---|---:|
| Source datasets registered | 18 |
| Calendar days | 3,287 |
| Paired observations | 14,509,312 |
| Common ever-valid cells | 4,417 |
| Common complete-period cells | 4,374 |
| Complete-mask spatial retention | 99.0265% |
| Paired coverage relative to valid overlapping IMD | 89.0313% |
| Conservation days passed | 3,287/3,287 |
| Maximum absolute conservation error (mm sr) | 1.53374824e-09 |
| Maximum absolute relative conservation error (%) | 4.04553616e-07 |

## Methodology

- Existing conservative regridding functions reused.
- Strict valid source-area support retained.
- Missing values represented by NaN.
- Original date labels preserved without temporal shifting.
- Independent rainfall validity and daily paired mask retained.
- Fixed complete-period mask generated for subsequent assessment.
- Annual common-grid files retained separately.
- 2020 pilot regression reported passed during M9 processing.

## Provenance

IPED Version 7 is registered in the data manifest.
IMD local checksums are recorded; independent authentication
against publisher-provided checksums was not performed.

## Deliverables

- scripts/prepare_multiyear.py
- docs/m9/data_manifest.csv
- docs/m9/processing_summary.csv
- docs/m9/conservation_validation.csv
- Nine standardized IPED files
- Nine standardized IMD files
- Nine annual common-grid datasets
- Multi-year common spatial masks

## Remaining Scientific Decisions

- Daily accumulation-window alignment.
- Final spatial mask selection for downstream analyses.
- City spatial footprints.
- Seasonal wet-day percentile definitions.
- Quantile mapping methodology.

These decisions are reserved for the appropriate later milestones.

## Next Milestone

M10 - Date Alignment and Temporal Validation.

M10 has not been started.
