
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import skew, kurtosis


PROCESSED = Path("data/processed")
TABLES = Path("results/tables")
MAPS = Path("results/maps")

TABLES.mkdir(parents=True, exist_ok=True)
MAPS.mkdir(parents=True, exist_ok=True)


def descriptive_statistics(data, name):

    values = data.values
    valid = values[np.isfinite(values)].astype(
        np.float64
    )

    mean = np.mean(valid)
    sd = np.std(valid, ddof=0)

    q25, q50, q75, p90, p95, p99 = np.percentile(
        valid, [25, 50, 75, 90, 95, 99]
    )

    result = {
        "dataset": name,
        "total_observations": values.size,
        "valid_observations": valid.size,
        "missing_observations": (
            values.size - valid.size
        ),
        "valid_percentage": (
            100 * valid.size / values.size
        ),
        "mean_mm": mean,
        "median_mm": q50,
        "sd_mm": sd,
        "variance_mm2": np.var(valid),
        "minimum_mm": np.min(valid),
        "maximum_mm": np.max(valid),
        "range_mm": np.ptp(valid),
        "q25_mm": q25,
        "q75_mm": q75,
        "iqr_mm": q75 - q25,
        "cv_percent": (
            100 * sd / mean if mean > 0 else np.nan
        ),
        "skewness": skew(valid),
        "excess_kurtosis": kurtosis(valid),
        "p90_mm": p90,
        "p95_mm": p95,
        "p99_mm": p99,
        "wet_cell_day_percent": (
            100 * np.mean(valid >= 1)
        ),
        "dry_cell_day_percent": (
            100 * np.mean(valid < 1)
        ),
        "zero_rainfall_percent": (
            100 * np.mean(valid == 0)
        )
    }

    return result


def temporal_statistics(data):

    valid = data.notnull()
    valid_days = valid.sum("time")

    mean = data.mean("time", skipna=True)
    sd = data.std("time", skipna=True, ddof=0)

    stats = xr.Dataset({

        "mean": mean,

        "sd": sd,

        "variance": data.var(
            "time", skipna=True
        ),

        "minimum": data.min(
            "time", skipna=True
        ),

        "maximum": data.max(
            "time", skipna=True
        ),

        "annual_total": data.sum(
            "time", skipna=True,
            min_count=366
        ),

        "wet_days": (
            (data >= 1).sum("time")
        ).where(valid_days > 0),

        "dry_days": (
            (data < 1).sum("time")
        ).where(valid_days > 0),

        "valid_days": valid_days,

        "missing_days": (
            data.sizes["time"] - valid_days
        ),

        "cv_percent": (
            100 * sd / mean.where(mean > 0)
        )
    })

    return stats


def area_weighted_daily(data):

    # Fixed spatial mask: use only cells
    # having valid rainfall on every day.

    complete_mask = data.notnull().all("time")

    stable = data.where(complete_mask)

    # Relative spherical cell-area weights
    weights = np.cos(
        np.deg2rad(stable.lat)
    )

    weighted = stable.weighted(weights)

    daily_mean = weighted.mean(
        dim=("lat", "lon")
    )

    daily_sd = weighted.std(
        dim=("lat", "lon")
    )

    return xr.Dataset({
        "area_weighted_mean": daily_mean,
        "area_weighted_spatial_sd": daily_sd
    })


def analyze_dataset(filename, name):

    print("\n" + "=" * 65)
    print("ANALYZING:", name)
    print("=" * 65)

    with xr.open_dataset(
        PROCESSED / filename
    ) as ds:

        data = ds["rainfall"].load()

    summary = descriptive_statistics(data, name)

    for key, value in summary.items():
        print(f"{key}: {value}")

    spatial = temporal_statistics(data)

    spatial.to_netcdf(
        MAPS / f"{name}_temporal_statistics.nc"
    )

    daily = area_weighted_daily(data)

    daily_df = daily.to_dataframe()

    daily_df.to_csv(
        TABLES / f"{name}_daily_statistics.csv"
    )

    rainfall = daily["area_weighted_mean"]

    monthly = rainfall.resample(
        time="MS"
    ).sum(skipna=False)

    monthly.to_dataframe(
        name="rainfall_mm"
    ).to_csv(
        TABLES / f"{name}_monthly_rainfall.csv"
    )

    seasonal = {
        "Winter_JF": [1, 2],
        "Pre_Monsoon_MAM": [3, 4, 5],
        "Monsoon_JJAS": [6, 7, 8, 9],
        "Post_Monsoon_OND": [10, 11, 12]
    }

    seasonal_rows = []

    for season, months in seasonal.items():

        subset = rainfall.where(
            rainfall.time.dt.month.isin(months),
            drop=True
        )

        seasonal_rows.append({
            "dataset": name,
            "season": season,
            "days": subset.sizes["time"],
            "total_rainfall_mm": float(
                subset.sum(skipna=False)
            ),
            "mean_daily_rainfall_mm": float(
                subset.mean()
            )
        })

    pd.DataFrame(seasonal_rows).to_csv(
        TABLES / f"{name}_seasonal_rainfall.csv",
        index=False
    )

    summary["area_weighted_daily_mean_mm"] = (
        float(rainfall.mean())
    )

    summary["area_weighted_temporal_sd_mm"] = (
        float(rainfall.std())
    )

    summary["area_weighted_annual_total_mm"] = (
        float(rainfall.sum(skipna=False))
    )

    summary["complete_grid_cells"] = int(
        data.notnull().all("time").sum()
    )

    print("\nArea-weighted annual rainfall:",
          summary["area_weighted_annual_total_mm"])

    print("Completed:", name)

    return summary


results = []

results.append(
    analyze_dataset(
        "iitd_mean_2020.nc",
        "IITD_0p10"
    )
)

results.append(
    analyze_dataset(
        "imd_full_2020.nc",
        "IMD_0p25"
    )
)

results.append(
    analyze_dataset(
        "imd_common_2020.nc",
        "IMD_overlap_0p25"
    )
)

summary = pd.DataFrame(results)

summary.to_csv(
    TABLES / "native_statistics_2020.csv",
    index=False
)

summary.to_excel(
    TABLES / "native_statistics_2020.xlsx",
    index=False
)

print("\n" + "=" * 65)
print("NATIVE STATISTICAL ANALYSIS COMPLETE")
print("=" * 65)

print(summary.T.to_string())
