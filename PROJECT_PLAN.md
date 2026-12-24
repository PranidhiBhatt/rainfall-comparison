# Master Project Plan

Version: 2.0

## Phase I - Completed 2020 Pilot

M1-M8 established the single-year scientific workflow:

- Data inspection and preprocessing
- Native-resolution statistical analysis
- Ensemble uncertainty analysis
- Four regridding algorithms
- Common-grid statistical comparison
- Scientific validation
- Visualizations and research reporting

The pilot selected conservative regridding as the preferred
fine-to-coarse aggregation method.

## Phase II - Full Internship Assignment

Study period: 2015-2023 inclusive (3,287 calendar days).

### M9 - Multi-Year Data Acquisition and Common-Grid Preparation

- Inventory and obtain IPED mean and IMD daily rainfall for 2015-2023.
- Validate source metadata, dates, coordinates and units.
- Review the existing preprocessing and conservative regridding code.
- Extend processing to the required years.
- Aggregate IPED onto the actual IMD grid using area means.
- Establish and document the common valid mask.
- Validate common-grid outputs.

Deliverable: Validated 2015-2023 common-grid rainfall datasets.

### M10 - Date Alignment and Temporal Validation

- Verify daily accumulation-window conventions.
- Calculate D-1, D and D+1 correlations averaged over India.
- Compare lag correlations on comparable valid samples.
- Identify whether same-day agreement is strongest.
- Document any temporal offset or ambiguity.

Deliverable: Date-alignment validation report.

### M11 - Grid-Level Seasonal Statistical Analysis

Analyze JJAS, OND and the full calendar year.

- Mean rainfall ratio: IMD divided by IPED.
- Daily Pearson and Spearman correlations.
- Frequencies and differences at rainfall thresholds of
  2.5, 10, 25 and 65 mm.
- Wet-day P95 and P99.
- Hit rate, false-alarm ratio and F1 at 10 and 25 mm.
- IPED as the event reference dataset.
- Scientific maps and statistical tables.

Deliverable: Grid-level seasonal and annual analysis.

### M12 - City-Level Analysis and Extreme Events

- Establish the IMD cells covering each city's original IPED points.
- Calculate the M11 statistics for each city and analysis period.
- Identify the 20 wettest days in each dataset for each city.
- Calculate date overlap and compare event rainfall amounts.

Deliverable: City-level statistical and extreme-event tables.

### M13 - Interannual Stability and Drift

- Calculate yearly IMD/IPED rainfall ratios.
- Calculate yearly rainfall event counts.
- Examine stability, trends and possible drift.
- Distinguish observed changes from unsupported causal explanations.

Deliverable: Interannual comparison and stability report.

### M14 - Quantile Mapping and Independent Evaluation

- Fit city-specific IMD-to-IPED quantile mappings on 2015-2020.
- Apply the fitted mappings to 2021-2023.
- Prevent training and testing data leakage.
- Evaluate event frequencies and F1 before and after adjustment.
- Document treatment of zeros, ties and extreme tails.

Deliverable: Independent quantile-mapping evaluation.

### M15 - Real-Time vs Final IMD and Final Report

- Obtain archived July 2025 real-time IMD rainfall.
- Obtain finalized 2025 IMD rainfall.
- Align and compare the corresponding grids and dates.
- Quantify rainfall revisions.
- Integrate all assignment results into the final report.

Deliverable: Complete internship research report and scientific outputs.

## Assignment Traceability

| Requirement | Milestone |
|---|---|
| Common-grid area-mean aggregation | M9 |
| D-1, D, D+1 date alignment | M10 |
| Grid-level seasonal statistics | M11 |
| Statistical tables for 16 cities | M12 |
| Top 20 wettest dates per city | M12 |
| Annual stability and drift | M13 |
| Quantile mapping | M14 |
| July 2025 real-time vs final IMD | M15 |

## Required Cities

Mumbai, Kochi, Chennai, Surat, Bhopal, Jabalpur,
Ahmedabad, Rajkot, Indore, Raipur, Vadodara, Kanpur,
Nagpur, Nashik, Guwahati and Agra.

## Completion Policy

Every milestone must have documented deliverables and essential validation.

M9 must not change the historical 2020 baseline.
