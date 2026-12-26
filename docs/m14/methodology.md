# M14 approved methodology

User approved the deterministic model specification before implementation.
Use the validated M12 paired daily city aggregates and fixed footprints on original dates.
Mumbai, Chennai and Surat retain reduced footprints; primary Kochi stays unavailable.
Separate nearby-grid-cell Kochi proxy (10.00 N, 76.50 E) never enters primary summaries.

Calibration: 2015-01-01 to 2020-12-31 (2192 days); evaluation: 2021-01-01
to 2023-12-31 (1095 days). One annual empirical mapping per supported city,
separate proxy model, no seasonal extra models or test-period tuning.
Each calibration series includes zeros and positive observations. At least 20
strictly positive values in each distribution; insufficient samples produce
an unavailable model, not an alternate model. Unexpected missing, negative
or infinite values in supported inputs cause failure. Primary Kochi has NaNs.
For sorted calibration samples, plotting positions are (i-0.5)/n (i=1..n).
For source ties use the average of their plotting positions. For each unique
positive source value compute the target quantile by linear interpolation of
sorted target values on their plotting positions (endpoints clamped).
Add (0,0), linearly interpolate mapped knots, preserve exact source zeros.
Above the greatest source knot, add the original excess to its mapped value
(unit slope). Below the smallest positive knot, interpolate from origin.
Flag extrapolation; no stochastic correction or clipping of positive extremes.
The method may not correct excess dry-day occurrence. The 2.5 mm wet-day
threshold is retained for statistics only, not as a fitting filter.

Fit reads calibration fields only; apply reads evaluation IMD, city/date and
fixed footprint identity only, not evaluation IPED or paired flags.
Model JSONs store both calibration distributions, plotting knots, diagnostics,
configuration and content-derived identities. Freeze model hashes before apply;
freeze correction-only CSV hashes before evaluation IPED is read. Evaluation
joins by exact city/date and verifies unchanged original IMD. SHA256 hashing
of source files is integrity-only and does not inform any model parameters.

Evaluation uses matched finite IPED, original and corrected samples, minimum
90% paired coverage, M11 cell_stats definitions: counts/frequencies at
2.5/10/25/65 mm; differences in percentage points; HR/FAR/F1 at 10/25 mm;
mean ratio IMD/IPED; Pearson, average-rank Spearman; wet-day P95/P99 linear,
minimum 20/100 wet observations; undefined remains NaN. Cumulative totals
require complete calendar coverage. Additional MAE, RMSE, signed bias,
all-day linear empirical quantiles and two-sample CDF maximum distance
(KS statistic only, no p-value or significance claim). Improvement is positive
for lower absolute bias/frequency error, lower FAR/MAE/RMSE/CDF distance
or higher HR/F1/correlation; ratio error measured relative to 1. P95/P99 and
total differences use absolute error reduction. Deltas within 1e-12 are
classified unchanged (not a rainfall threshold). Equal-city summary uses only
matched finite before/after city metrics; no pooling or proxy substitution.
Fixed city order follows assignment. Representative daily series preselected:
Mumbai and Bhopal, plus separate proxy. No evaluation-driven method selection.

This is independent temporal evaluation conditional on inherited M12 fixed
complete-period spatial support, not a fully prospective deployment test.
IPED is reference, not independent truth. Distribution agreement does not
establish timing/forecast accuracy, causality, or generalization after 2023.
Historical M8-M13 files retained; M13 README/PROGRESS authorized updates
anchored by M13 Git baseline. No raw datasets or geometry are modified.
