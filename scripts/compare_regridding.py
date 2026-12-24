
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from scipy.stats import skew, kurtosis


PROCESSED = Path("data/processed")
REGRIDDED = Path("data/regridded")
TABLES = Path("results/tables")
MAPS = Path("results/maps")

TABLES.mkdir(parents=True, exist_ok=True)
MAPS.mkdir(parents=True, exist_ok=True)

METHODS = [
    "conservative",
    "bilinear",
    "nearest",
    "idw"
]

WET_THRESHOLD = 1.0


# ================================================
# LOAD AND VALIDATE DATASETS
# ================================================

def load_rainfall(path):

    with xr.open_dataset(path) as ds:
        data = ds["rainfall"].load()

    assert data.dims == ("time", "lat", "lon")
    assert data.shape == (366, 121, 117)
    assert data.attrs.get("units") == "mm"
    assert not np.isinf(data.values).any()
    assert not (data.values < 0).any()

    return data


reference = load_rainfall(
    PROCESSED / "imd_common_2020.nc"
)

datasets = {}

for method in METHODS:

    data = load_rainfall(
        REGRIDDED / f"iitd_{method}_2020.nc"
    )

    for coord in ["time", "lat", "lon"]:

        assert np.array_equal(
            data[coord].values,
            reference[coord].values
        ), f"{method}: {coord} mismatch"

    datasets[method] = data

    print(method, "alignment validation: PASS")


# ================================================
# GENERATE COMMON VALID MASK
# ================================================

reference_valid = np.isfinite(
    reference.values
)

common_mask = reference_valid.copy()

for data in datasets.values():

    common_mask &= np.isfinite(
        data.values
    )

assert common_mask.any()

reference_count = int(reference_valid.sum())
common_count = int(common_mask.sum())

print("\nREFERENCE VALID OBSERVATIONS:",
      reference_count)

print("COMMON VALID OBSERVATIONS:",
      common_count)

print("COMMON COVERAGE (%):",
      100 * common_count / reference_count)

mask_da = xr.DataArray(
    common_mask.astype(np.int8),
    dims=reference.dims,
    coords=reference.coords,
    name="common_valid_mask"
)

mask_da.to_netcdf(
    MAPS / "common_comparison_mask_2020.nc"
)


# ================================================
# DESCRIPTIVE STATISTICS
# ================================================

def describe(values):

    values = np.asarray(
        values, dtype=np.float64
    )

    mean = np.mean(values)
    sd = np.std(values)

    return {
        "observations": values.size,
        "mean_mm": mean,
        "median_mm": np.median(values),
        "sd_mm": sd,
        "variance_mm2": np.var(values),
        "minimum_mm": np.min(values),
        "maximum_mm": np.max(values),
        "range_mm": np.ptp(values),
        "iqr_mm": (
            np.percentile(values, 75)
            - np.percentile(values, 25)
        ),
        "cv_percent": (
            100 * sd / mean
            if mean > 0 else np.nan
        ),
        "skewness": skew(values),
        "excess_kurtosis": kurtosis(values),
        "p90_mm": np.percentile(values, 90),
        "p95_mm": np.percentile(values, 95),
        "p99_mm": np.percentile(values, 99),
        "wet_percent": (
            100 * np.mean(
                values >= WET_THRESHOLD
            )
        ),
        "dry_percent": (
            100 * np.mean(
                values < WET_THRESHOLD
            )
        ),
        "zero_percent": (
            100 * np.mean(values == 0)
        )
    }


# ================================================
# PERFORMANCE METRICS
# ================================================

def divide(a, b):

    return a / b if b != 0 else np.nan


def performance(predicted, observed):

    p = np.asarray(
        predicted, dtype=np.float64
    )

    o = np.asarray(
        observed, dtype=np.float64
    )

    assert p.shape == o.shape
    assert np.isfinite(p).all()
    assert np.isfinite(o).all()

    error = p - o

    bias = np.mean(error)
    mae = np.mean(np.abs(error))
    rmse = np.sqrt(np.mean(error ** 2))

    r = (
        np.corrcoef(p, o)[0, 1]
        if np.std(p) > 0 and np.std(o) > 0
        else np.nan
    )

    alpha = divide(
        np.std(p), np.std(o)
    )

    beta = divide(
        np.mean(p), np.mean(o)
    )

    nse = 1 - divide(
        np.sum(error ** 2),
        np.sum((o - o.mean()) ** 2)
    )

    kge = 1 - np.sqrt(
        (r - 1) ** 2
        + (alpha - 1) ** 2
        + (beta - 1) ** 2
    )

    # Wet-day contingency table

    predicted_wet = p >= WET_THRESHOLD
    observed_wet = o >= WET_THRESHOLD

    hits = np.sum(
        predicted_wet & observed_wet
    )

    misses = np.sum(
        ~predicted_wet & observed_wet
    )

    false_alarms = np.sum(
        predicted_wet & ~observed_wet
    )

    correct_negatives = np.sum(
        ~predicted_wet & ~observed_wet
    )

    return {
        "paired_observations": p.size,
        "predicted_mean_mm": np.mean(p),
        "observed_mean_mm": np.mean(o),
        "predicted_sd_mm": np.std(p),
        "observed_sd_mm": np.std(o),
        "bias_mm": bias,
        "mae_mm": mae,
        "rmse_mm": rmse,
        "pbias_percent": (
            100 * divide(
                error.sum(), o.sum()
            )
        ),
        "pearson_r": r,
        "pearson_r_squared": r ** 2,
        "r2_prediction": nse,
        "nse": nse,
        "kge": kge,
        "sd_ratio": alpha,
        "mean_ratio": beta,
        "p95_error_mm": (
            np.percentile(p, 95)
            - np.percentile(o, 95)
        ),
        "p99_error_mm": (
            np.percentile(p, 99)
            - np.percentile(o, 99)
        ),
        "wet_frequency_error_pp": (
            100 * (
                predicted_wet.mean()
                - observed_wet.mean()
            )
        ),
        "hits": hits,
        "misses": misses,
        "false_alarms": false_alarms,
        "correct_negatives": correct_negatives,
        "pod": divide(
            hits, hits + misses
        ),
        "far": divide(
            false_alarms,
            hits + false_alarms
        ),
        "csi": divide(
            hits,
            hits + misses + false_alarms
        )
    }


# ================================================
# COMMON AND INDIVIDUAL COMPARISONS
# ================================================

descriptive_rows = []
common_rows = []
individual_rows = []

observed = reference.values[common_mask]

descriptive_rows.append({
    "dataset": "IMD",
    **describe(observed)
})

for method, data in datasets.items():

    print("\n" + "=" * 60)
    print("COMPARING:", method.upper())
    print("=" * 60)

    predicted = data.values[common_mask]

    descriptive_rows.append({
        "dataset": method,
        **describe(predicted)
    })

    common_result = performance(
        predicted, observed
    )

    common_rows.append({
        "method": method,
        **common_result
    })

    individual_mask = (
        reference_valid
        & np.isfinite(data.values)
    )

    individual_result = performance(
        data.values[individual_mask],
        reference.values[individual_mask]
    )

    individual_rows.append({
        "method": method,
        "coverage_percent": (
            100 * individual_mask.sum()
            / reference_count
        ),
        **individual_result
    })

    for key, value in common_result.items():
        print(f"{key}: {value}")


descriptive_df = pd.DataFrame(
    descriptive_rows
)

common_df = pd.DataFrame(common_rows)

individual_df = pd.DataFrame(
    individual_rows
)


# ================================================
# AREA-WEIGHTED TEMPORAL COMPARISON
# ================================================

# Use a fixed mask containing only locations
# valid in all five datasets on all 366 days.

stable_mask = xr.DataArray(
    common_mask.all(axis=0),
    dims=("lat", "lon"),
    coords={
        "lat": reference.lat,
        "lon": reference.lon
    }
)

stable_count = int(stable_mask.sum())

assert stable_count > 0

print("\nCOMMON COMPLETE GRID CELLS:",
      stable_count)

weights = np.cos(
    np.deg2rad(reference.lat)
)

all_datasets = {
    "IMD": reference,
    **datasets
}

daily_series = {}

for name, data in all_datasets.items():

    daily = data.where(
        stable_mask
    ).weighted(weights).mean(
        ("lat", "lon")
    )

    daily_series[name] = daily.values

daily_df = pd.DataFrame(
    daily_series,
    index=pd.to_datetime(
        reference.time.values
    )
)

daily_df.index.name = "time"

monthly_df = daily_df.resample(
    "MS"
).sum(min_count=1)

annual_df = pd.DataFrame({
    "dataset": daily_df.columns,
    "annual_total_mm": (
        daily_df.sum().values
    ),
    "daily_mean_mm": (
        daily_df.mean().values
    ),
    "daily_sd_mm": (
        daily_df.std(ddof=0).values
    )
})

imd_annual = daily_df["IMD"].sum()

annual_df["annual_bias_mm"] = (
    annual_df["annual_total_mm"]
    - imd_annual
)

annual_df["annual_bias_percent"] = (
    100 * annual_df["annual_bias_mm"]
    / imd_annual
)


# ================================================
# SEASONAL COMPARISON
# ================================================

seasons = {
    "Winter_JF": [1, 2],
    "Pre_Monsoon_MAM": [3, 4, 5],
    "Monsoon_JJAS": [6, 7, 8, 9],
    "Post_Monsoon_OND": [10, 11, 12]
}

seasonal_rows = []

for season, months in seasons.items():

    subset = daily_df[
        daily_df.index.month.isin(months)
    ]

    for name in daily_df.columns:

        total = subset[name].sum()
        observed_total = subset["IMD"].sum()

        seasonal_rows.append({
            "season": season,
            "dataset": name,
            "days": len(subset),
            "rainfall_mm": total,
            "bias_mm": (
                total - observed_total
            )
        })

seasonal_df = pd.DataFrame(
    seasonal_rows
)


# ================================================
# SPATIAL PERFORMANCE MAPS
# ================================================

common_da = mask_da.astype(bool)

for method, data in datasets.items():

    predicted = data.where(common_da)
    observed_da = reference.where(common_da)

    error = predicted - observed_da

    spatial = xr.Dataset({
        "bias": error.mean(
            "time", skipna=True
        ),
        "mae": np.abs(error).mean(
            "time", skipna=True
        ),
        "rmse": np.sqrt(
            (error ** 2).mean(
                "time", skipna=True
            )
        ),
        "predicted_mean": predicted.mean(
            "time", skipna=True
        ),
        "observed_mean": observed_da.mean(
            "time", skipna=True
        ),
        "predicted_sd": predicted.std(
            "time", skipna=True
        ),
        "observed_sd": observed_da.std(
            "time", skipna=True
        ),
        "correlation": xr.corr(
            predicted,
            observed_da,
            dim="time"
        ),
        "valid_days": common_da.sum(
            "time"
        )
    })

    spatial["sd_difference"] = (
        spatial["predicted_sd"]
        - spatial["observed_sd"]
    )

    spatial.to_netcdf(
        MAPS / f"{method}_performance_2020.nc"
    )

    print("Spatial performance saved:", method)


# ================================================
# METRIC-SPECIFIC ALGORITHM RANKING
# ================================================

ranking = common_df[["method"]].copy()

ranking["mae_rank"] = (
    common_df["mae_mm"].rank()
)

ranking["rmse_rank"] = (
    common_df["rmse_mm"].rank()
)

ranking["absolute_bias_rank"] = (
    common_df["bias_mm"].abs().rank()
)

ranking["correlation_rank"] = (
    common_df["pearson_r"].rank(
        ascending=False
    )
)

ranking["kge_rank"] = (
    common_df["kge"].rank(
        ascending=False
    )
)

ranking["sd_ratio_rank"] = (
    (common_df["sd_ratio"] - 1)
    .abs().rank()
)

ranking["p99_error_rank"] = (
    common_df["p99_error_mm"]
    .abs().rank()
)

ranking["csi_rank"] = (
    common_df["csi"].rank(
        ascending=False
    )
)

rank_columns = [
    column for column in ranking.columns
    if column.endswith("_rank")
]

ranking["average_metric_rank"] = (
    ranking[rank_columns].mean(axis=1)
)

ranking = ranking.sort_values(
    "average_metric_rank"
)


# ================================================
# EXPORT RESULTS
# ================================================

tables = {
    "common_descriptive": descriptive_df,
    "common_performance": common_df,
    "individual_performance": individual_df,
    "annual_comparison": annual_df,
    "seasonal_comparison": seasonal_df,
    "algorithm_ranking": ranking
}

for name, table in tables.items():

    table.to_csv(
        TABLES / f"{name}_2020.csv",
        index=False
    )

daily_df.to_csv(
    TABLES / "common_daily_rainfall_2020.csv"
)

monthly_df.to_csv(
    TABLES / "common_monthly_rainfall_2020.csv"
)

with pd.ExcelWriter(
    TABLES / "final_comparison_2020.xlsx",
    engine="openpyxl"
) as writer:

    for name, table in tables.items():

        table.to_excel(
            writer,
            sheet_name=name,
            index=False
        )

    daily_df.to_excel(
        writer,
        sheet_name="daily_rainfall"
    )

    monthly_df.to_excel(
        writer,
        sheet_name="monthly_rainfall"
    )


print("\nCOMMON DESCRIPTIVE STATISTICS")
print(descriptive_df.to_string(index=False))

print("\nCOMMON PERFORMANCE METRICS")
print(common_df.to_string(index=False))

print("\nANNUAL RAINFALL COMPARISON")
print(annual_df.to_string(index=False))

print("\nALGORITHM RANKING")
print(ranking.to_string(index=False))

print("\nM6 STATISTICAL COMPARISON COMPLETE")
