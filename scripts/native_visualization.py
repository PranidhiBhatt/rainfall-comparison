
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import xarray as xr


TABLES = Path("results/tables")
MAPS = Path("results/maps")
PLOTS = Path("results/plots")

PLOTS.mkdir(parents=True, exist_ok=True)


# 1. Descriptive statistics comparison

summary = pd.read_csv(
    TABLES / "native_statistics_2020.csv"
)

parameters = [
    "mean_mm",
    "sd_mm",
    "median_mm",
    "p90_mm",
    "p95_mm",
    "p99_mm"
]

for parameter in parameters:

    plt.figure(figsize=(8, 5))

    plt.bar(
        summary["dataset"],
        summary[parameter]
    )

    plt.title(parameter.replace("_", " ").title())
    plt.ylabel("Rainfall (mm)")
    plt.tight_layout()

    plt.savefig(
        PLOTS / f"{parameter}.png",
        dpi=300
    )

    plt.close()


# 2. Monthly rainfall comparison

plt.figure(figsize=(11, 5))

for name in [
    "IITD_0p10",
    "IMD_0p25",
    "IMD_overlap_0p25"
]:

    df = pd.read_csv(
        TABLES / f"{name}_monthly_rainfall.csv"
    )

    df["time"] = pd.to_datetime(df["time"])

    plt.plot(
        df["time"],
        df["rainfall_mm"],
        marker="o",
        label=name
    )

plt.title("Monthly Area-Weighted Rainfall - 2020")
plt.ylabel("Rainfall (mm)")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    PLOTS / "monthly_rainfall_comparison.png",
    dpi=300
)

plt.close()


# 3. Daily rainfall time series

plt.figure(figsize=(14, 5))

for name in [
    "IITD_0p10",
    "IMD_0p25",
    "IMD_overlap_0p25"
]:

    df = pd.read_csv(
        TABLES / f"{name}_daily_statistics.csv"
    )

    df["time"] = pd.to_datetime(df["time"])

    plt.plot(
        df["time"],
        df["area_weighted_mean"],
        label=name,
        linewidth=0.8
    )

plt.title("Daily Area-Weighted Rainfall - 2020")
plt.ylabel("Rainfall (mm)")
plt.legend()
plt.tight_layout()

plt.savefig(
    PLOTS / "daily_rainfall_comparison.png",
    dpi=300
)

plt.close()


# 4. Spatial rainfall maps

names = [
    "IITD_0p10",
    "IMD_0p25",
    "IMD_overlap_0p25"
]

parameters = [
    "mean",
    "sd",
    "variance",
    "maximum",
    "annual_total",
    "wet_days",
    "dry_days"
]

units = {
    "mean": "mm",
    "sd": "mm",
    "variance": "mm squared",
    "maximum": "mm",
    "annual_total": "mm",
    "wet_days": "days",
    "dry_days": "days"
}

for parameter in parameters:

    # Use a common color scale across datasets
    # for the same statistical parameter.

    arrays = {}

    for name in names:

        with xr.open_dataset(
            MAPS / f"{name}_temporal_statistics.nc"
        ) as ds:

            arrays[name] = ds[parameter].load()

    vmax = max(
        float(data.max(skipna=True))
        for data in arrays.values()
    )

    for name, data in arrays.items():

        plt.figure(figsize=(8, 7))

        plt.pcolormesh(
            data.lon,
            data.lat,
            data.values,
            shading="auto",
            cmap="viridis",
            vmin=0,
            vmax=vmax
        )

        plt.colorbar(label=units[parameter])

        plt.title(f"{name}: {parameter} - 2020")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")

        plt.xlim(66.5, 100)
        plt.ylim(6.5, 38.5)

        plt.tight_layout()

        plt.savefig(
            PLOTS / f"{name}_{parameter}_map.png",
            dpi=300
        )

        plt.close()

print("ALL BASELINE VISUALIZATIONS GENERATED")
