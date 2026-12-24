
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


TABLES = Path("results/tables")
MAPS = Path("results/maps")

common = pd.read_csv(
    TABLES / "common_performance_2020.csv"
)

individual = pd.read_csv(
    TABLES / "individual_performance_2020.csv"
)

descriptive = pd.read_csv(
    TABLES / "common_descriptive_2020.csv"
)

annual = pd.read_csv(
    TABLES / "annual_comparison_2020.csv"
)

monthly = pd.read_csv(
    TABLES / "common_monthly_rainfall_2020.csv"
)

seasonal = pd.read_csv(
    TABLES / "seasonal_comparison_2020.csv"
)

assert len(common) == 4
assert len(individual) == 4
assert len(descriptive) == 5

print("Dataset counts: PASS")

assert common["paired_observations"].nunique() == 1

assert descriptive["observations"].nunique() == 1

assert np.allclose(
    common["observed_mean_mm"],
    common["observed_mean_mm"].iloc[0]
)

assert np.allclose(
    common["observed_sd_mm"],
    common["observed_sd_mm"].iloc[0]
)

print("Identical comparison samples: PASS")

with xr.open_dataset(
    MAPS / "common_comparison_mask_2020.nc"
) as ds:

    count = int(
        ds["common_valid_mask"].sum()
    )

assert count == common["paired_observations"].iloc[0]

assert np.all(
    individual["paired_observations"] >= count
)

print("Common mask consistency: PASS")

assert np.all(
    common["rmse_mm"] + 1e-10
    >= common["mae_mm"]
)

assert np.all(
    common["mae_mm"] + 1e-10
    >= common["bias_mm"].abs()
)

print("Error metric consistency: PASS")

assert common["pearson_r"].between(
    -1, 1
).all()

assert common["pearson_r_squared"].between(
    0, 1
).all()

assert (common["nse"] <= 1).all()
assert (common["kge"] <= 1).all()

print("Performance metric bounds: PASS")

assert np.allclose(
    descriptive["variance_mm2"],
    descriptive["sd_mm"] ** 2
)

assert np.allclose(
    descriptive["wet_percent"]
    + descriptive["dry_percent"],
    100
)

print("Descriptive statistics consistency: PASS")

for _, row in common.iterrows():

    contingency_total = (
        row["hits"]
        + row["misses"]
        + row["false_alarms"]
        + row["correct_negatives"]
    )

    assert contingency_total == (
        row["paired_observations"]
    )

    for metric in ["pod", "far", "csi"]:

        assert 0 <= row[metric] <= 1

print("Rainfall event detection metrics: PASS")

assert len(monthly) == 12

for _, row in annual.iterrows():

    name = row["dataset"]

    assert np.isclose(
        monthly[name].sum(),
        row["annual_total_mm"]
    )

    seasonal_total = seasonal.loc[
        seasonal["dataset"] == name,
        "rainfall_mm"
    ].sum()

    assert np.isclose(
        seasonal_total,
        row["annual_total_mm"]
    )

print("Monthly and seasonal totals: PASS")

for method in [
    "conservative",
    "bilinear",
    "nearest",
    "idw"
]:

    with xr.open_dataset(
        MAPS / f"{method}_performance_2020.nc"
    ) as ds:

        assert ds["rmse"].shape == (121, 117)

        assert not (
            ds["rmse"].values < 0
        ).any()

        assert not (
            ds["mae"].values < 0
        ).any()

        assert int(
            ds["valid_days"].sum()
        ) == count

    print(method, "spatial metrics: PASS")

print("\nALL COMPARISON VALIDATIONS PASSED")
