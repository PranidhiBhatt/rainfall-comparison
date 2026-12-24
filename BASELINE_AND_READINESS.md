# 2020 Pilot Baseline and M9 Readiness

## Historical Baseline

These are the reported M8 results. They are not newly regenerated
results from the abbreviated cleanup.

| Metric | Reported Value |
|---|---|
| Study year | 2020 |
| Daily records | 366 |
| Common paired observations | 1,615,299 |
| Common complete spatial cells | 4,413 |
| Common observation coverage | 89.02% |
| Conservative Pearson correlation | 0.7272 |
| Conservative RMSE | 7.4041 mm |
| Conservative MAE | 2.7429 mm |
| Conservative NSE | 0.5219 |
| Conservative KGE | 0.6536 |
| Conservation validation | 366/366 days |
| Maximum relative conservation error | Approx. 3.375e-7 percent |
| Final scientific visualizations | 31 |
| Preferred algorithm | Conservative |

## Existing Project Inventory

- Original rainfall datasets: 3
- Processed datasets: 4
- Regridded datasets: 4
- Statistical NetCDF maps: 8
- Python scripts: 13
- Scientific figures: 60
- Historical text reports: 12
- CSV tables: 22
- Excel workbooks: 2

## Baseline Preservation

- Git tag: m8-pre-cleanup-baseline
- Project backup: User confirmed
- Dataset checksum verification: User confirmed
- NetCDF datasets excluded from Git
- Existing scientific directory structure retained

Backup receipts and checksum values are retained separately
by the project owner.

## Environment

- Python: 3.11.9, 64-bit
- RAM: 31.48 GB
- CPU: Intel Core Ultra 7 255U
- CPU cores: 12
- Logical processors: 14
- Available storage at C1 inspection: 134.82 GB
- Dependency compatibility check at C1: Passed

## Additional Data Requirements

| Dataset | Status |
|---|---|
| IPED mean 2020 | Present |
| IPED ensemble SD 2020 | Present |
| IMD daily rainfall 2020 | Present |
| IPED mean 2015-2019 and 2021-2023 | Not present in inspected project |
| IMD daily rainfall 2015-2019 and 2021-2023 | Not present in inspected project |
| Original IPED city grid-point definitions | Availability unverified |
| July 2025 archived real-time IMD | Availability unverified |
| Finalized 2025 IMD | Availability unverified |

## Unresolved Scientific Decisions

- Exact wet-day threshold for P95 and P99.
- Common valid mask policy.
- Treatment of partially covered destination cells.
- Daily rainfall accumulation-window conventions.
- City spatial footprint definitions and aggregation.
- Quantile mapping treatment of zeros, ties and extreme values.

## Known Technical Limitations

- Existing scripts were developed primarily for 2020.
- Hardcoded paths, years and assumptions require review where relevant.
- Nine-year processing has not been validated.
- Exhaustive code refactoring was deferred.
- The full scientific audit was abbreviated at user request.
- Exact final regression execution results must be retained
  or reconfirmed when required.

## M9 Readiness

The project is prepared to begin M9 development based on the
existing pilot, preserved baseline and user-confirmed cleanup tasks.

Readiness does not imply that all remaining datasets are available
or that the multi-year pipeline is already implemented.

M9 must begin with data inventory, acquisition and validation.
