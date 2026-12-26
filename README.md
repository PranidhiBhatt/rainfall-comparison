# Rainfall Regridding and Comparative Analysis

## Project Overview

Scientific comparison of IIT Delhi Indian Precipitation Ensemble Dataset
(IPED) 0.1-degree daily rainfall and India Meteorological Department
(IMD) 0.25-degree daily rainfall.

The objective is to evaluate differences in rainfall distribution,
occurrence, extremes and temporal agreement, and assess whether IMD
rainfall can be adjusted to match IPED characteristics.

## Project Status

- M1–M8: Completed historical 2020 pilot.
- M9–M14: Completed and committed multi-year study.
- M15: Numerical audit and final report approved; final closure authorized.
- Final milestone count: 15/15 (100%) upon successful commit, annotated tag and remote verification.
- No next development milestone. Scientific limitations remain documented.

## Technology Stack

- Python 3.11.9
- NumPy, Pandas, Xarray
- SciPy, Scikit-learn
- NetCDF4, h5netcdf
- Matplotlib, Seaborn
- Dask
- Pytest
- Git and GitHub

## Project Structure

    data/raw/        Original rainfall datasets
    data/processed/  Standardized datasets
    data/regridded/  Common-grid rainfall datasets
    scripts/         Scientific processing and analysis
    results/maps/    Spatial statistical outputs
    results/plots/   Scientific figures
    results/tables/  Statistical tables
    docs/            Research and validation reports

## Environment Setup

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Original rainfall datasets must be obtained separately because NetCDF
files are intentionally excluded from Git.

## Scientific Workflow

1. Inspect source datasets.
2. Standardize coordinates, dates and rainfall values.
3. Compute native-resolution statistics.
4. Evaluate IPED ensemble uncertainty.
5. Regrid IPED onto the IMD grid.
6. Compare rainfall statistics on a common valid sample.
7. Validate scientific results and conservation.
8. Generate scientific figures and reports.

Existing scripts may contain 2020-specific assumptions.
Do not run them against multi-year datasets without reviewing them.

## Authoritative Assignment

The document IMD vs IPED.pdf defines the remaining internship requirements.

## Important Documents

- AGENTS.md
- PROJECT_PLAN.md
- PROGRESS.md
- BASELINE_AND_READINESS.md
- Historical validation reports in docs/

## Multi-Year Rainfall Dataset

The M9 pipeline prepares annual common-grid IPED and IMD
rainfall datasets for 2015-2023.

Run the pipeline using:

    python scripts/prepare_multiyear.py

Generated datasets are stored under data/m9/.
Validation reports are stored under docs/m9/.

The original 2020 pilot remains preserved separately.

See docs/m9/M9_COMPLETION_REPORT.md for scientific results.

## Research checkpoint: Milestone 10 completed

Historical project status at the M10 checkpoint.

- Master Project Plan: Version 2.0
- Completed milestones: 10/15 (66.67%)
- Study period: 2015-2023
- Same-day temporal Pearson correlation: 0.97636959
- Temporal adjustment: None
- Next milestone: M11 - Grid-Level Seasonal Statistical Analysis
- M11 status: Not started

See docs/m10/M10_COMPLETION_REPORT.md.

## Milestone 11 - Completed

Grid-level seasonal rainfall analysis for 2015-2023.

- JJAS, OND and annual statistics.
- 4413 eligible common-grid cells per season.
- 129 scientific statistical fields.
- Seven CSV tables and eleven multi-panel figures.
- All three seasonal saved-output validations passed.
- M9 and M10 protected analytical inputs preserved.

Completion report: docs/m11/M11_COMPLETION_REPORT.md

Completed milestones: 11/15.
Overall milestone progress: 73.33 percent.
Next milestone: M12 - City-Level Analysis and Extreme Events.

## Milestone 12 - Completed

City-level rainfall and extreme-event analysis for 2015-2023.

- 16 municipal footprint definitions validated.
- 15 supported primary cities.
- 12 full mapped footprints and three reduced footprints.
- Kochi primary footprint unavailable; separate exploratory
  nearby-cell proxy retained.
- 49,305 paired primary city-day observations.
- 48 seasonal records, including 45 supported records.
- Primary top-20 extreme-event mean overlap: 60%.
- Ten scientific figures generated and reviewed.
- Saved-output numerical validation passed.
- Historical analytical inputs and results preserved.

Completion report: docs/m12/M12_COMPLETION_REPORT.md

Completed milestones: 12/15.
Overall milestone progress: 80%.
Checkpoint: m12-complete.
Next milestone: M13 - Interannual Stability and Drift Analysis.
M13 has not been started.


## Research checkpoint: Milestone 13 scientific completion

- Master Project Plan v2.0; 2015–2023 fixed complete-period common support: 4,374 cells.
- National 27, grid 118,098, primary city 432 (405 supported), separate proxy 27 year-season records.
- Independent saved-output audit passed; 246 historical files preserved before authorized README/PROGRESS updates.
- OND 2018 extreme local ratio traced to an almost-zero IPED denominator; no observations removed or modified.
- Eleven scientific figures; see docs/m13/M13_COMPLETION_REPORT.md and M13_FINAL_VALIDATION.md.
- Milestones: 13/15 (86.67%) upon final visual confirmation and Git closure at m13-complete.
- Next: M14 — Quantile Mapping and Independent Test-Period Evaluation; not started.

## Milestone 14 — Quantile Mapping and Independent Test-Period Evaluation

- Fit 15 independent primary city mappings on 2015–2020; separate Kochi proxy model.
- Held-out 2021–2023 evaluation: 16,425 paired primary city-days; Kochi primary unavailable.
- All twelve mean absolute event-frequency errors and six mean F1 scores improved; some city-level metrics and hit rates deteriorated.
- Annual MAE 2.6312 to 2.0901 mm; RMSE 6.3722 to 4.3939 mm; F1 at 10/25 mm 0.7094 to 0.7276 and 0.5180 to 0.5575.
- Independent saved-output and leakage audits passed; 286 historical files protected before authorized documentation updates; 12 figures reviewed.
- Completion report: docs/m14/M14_COMPLETION_REPORT.md; final validation: docs/m14/M14_FINAL_VALIDATION.md.
- Completed milestones upon Git closure: 14/15 (93.33%); checkpoint m14-complete.
- Next: M15 — Real-Time vs Final IMD Comparison and Final Integrated Research Report. Not started.

## Milestone 15 — Final project completion

Historical progress entries above describe their original checkpoint dates. M14 checkpoint verified at a30d3f3e05b19025a7ca03e5c15d4d861bad8498.

- M15.1–M15.5: approved methodology, acquisition, analysis, independent validation and integrated report complete.
- M15.6: project owner accepts documented limitation and authorizes formal closure.
- 31 July 2025 paired days, 153,884 paired cell-days, 4,964 fixed complete cells.
- Independent audit: 383 protected input and 23 result hashes; eight figures decoded.
- Same frozen M14 models; revision sensitivity is not independent IPED accuracy.
- Complete report: [Word](reports/Final_Rainfall_Regridding_Research_Report.docx) and [PDF](reports/Final_Rainfall_Regridding_Research_Report.pdf).
- [M15 completion](docs/m15/M15_COMPLETION_REPORT.md), [validation](docs/m15/M15_FINAL_VALIDATION.md), [assignment matrix](docs/m15/ASSIGNMENT_COMPLETION_MATRIX.md).
- Target annotated checkpoint: m15-complete. Completion is conditional on confirmed local and remote commit/tag identity.

On 2026-12-26, project owner Pranidhi Bhatt explicitly stated: "I accept documentation limitation and approve this report. So let's complete in single implementation batch". This is approval of the integrated report and administrative closure with the documented limitations; it does not authenticate the first-issued real-time vintage or establish physical accumulation-window equivalence.

First-issued July 2025 provisional vintage and physical accumulation-window equivalence remain unverified. No independent July 2025 IPED observations were available.
