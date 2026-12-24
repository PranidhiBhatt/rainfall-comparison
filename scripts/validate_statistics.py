
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


TABLES = Path("results/tables")
MAPS = Path("results/maps")

summary = pd.read_csv(
    TABLES / "native_statistics_2020.csv"
)

assert len(summary) == 3

for _, row in summary.iterrows():

    name = row["dataset"]

    print("\nValidating:", name)

    assert row["valid_observations"] > 0

    assert (
        row["valid_observations"]
        + row["missing_observations"]
        == row["total_observations"]
    )

    assert row["minimum_mm"] >= 0

    assert row["minimum_mm"] <= row["mean_mm"]
    assert row["mean_mm"] <= row["maximum_mm"]

    assert np.isclose(
        row["variance_mm2"],
        row["sd_mm"] ** 2
    )

    assert (
        row["p90_mm"]
        <= row["p95_mm"]
        <= row["p99_mm"]
        <= row["maximum_mm"]
    )

    assert np.isclose(
        row["wet_cell_day_percent"]
        + row["dry_cell_day_percent"],
        100
    )

    monthly = pd.read_csv(
        TABLES / f"{name}_monthly_rainfall.csv"
    )

    assert len(monthly) == 12

    annual = row[
        "area_weighted_annual_total_mm"
    ]

    assert np.isclose(
        monthly["rainfall_mm"].sum(),
        annual
    )

    seasonal = pd.read_csv(
        TABLES / f"{name}_seasonal_rainfall.csv"
    )

    assert seasonal["days"].sum() == 366

    assert np.isclose(
        seasonal["total_rainfall_mm"].sum(),
        annual
    )

    with xr.open_dataset(
        MAPS / f"{name}_temporal_statistics.nc"
    ) as ds:

        valid = ds["valid_days"]

        assert int(valid.max()) == 366

        counted_days = (
            ds["wet_days"] + ds["dry_days"]
        ).where(valid > 0)

        assert np.allclose(
            counted_days.values,
            valid.where(valid > 0).values,
            equal_nan=True
        )

    print("Observation counts: PASS")
    print("Mean and range: PASS")
    print("Variance and SD: PASS")
    print("Percentile ordering: PASS")
    print("Wet and dry frequencies: PASS")
    print("Monthly accumulation: PASS")
    print("Seasonal accumulation: PASS")
    print("Grid-wise day counts: PASS")

print("\nALL STATISTICAL VALIDATIONS PASSED")
