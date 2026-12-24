# Rainfall Regridding and Comparative Analysis

## Project Overview

Scientific comparison of IIT Delhi Indian Precipitation Ensemble Dataset
(IPED) 0.1-degree daily rainfall and India Meteorological Department
(IMD) 0.25-degree daily rainfall.

The objective is to evaluate differences in rainfall distribution,
occurrence, extremes and temporal agreement, and assess whether IMD
rainfall can be adjusted to match IPED characteristics.

## Project Status

- M1-M8: Completed 2020 pilot study.
- Pre-M9 cleanup: Abbreviated preservation and readiness process.
- M9-M15: Full internship assignment, pending implementation.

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
