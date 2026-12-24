
import numpy as np
import pandas as pd
import xarray as xr

from regrid import (
    conservative_weights,
    cell_areas
)

with xr.open_dataset(
    "data/processed/iitd_mean_2020.nc"
) as ds:

    source = ds["rainfall"].load()

with xr.open_dataset(
    "data/processed/imd_common_2020.nc"
) as ds:

    target = ds["rainfall"].load()

with xr.open_dataset(
    "data/regridded/iitd_conservative_2020.nc"
) as ds:

    result = ds["rainfall"].load()

weights = conservative_weights(
    source, target
)

target_area = cell_areas(
    target.lat.values,
    target.lon.values
).ravel()

rows = []

for day in range(source.sizes["time"]):

    src = source.isel(time=day).values.ravel()
    dst = result.isel(time=day).values.ravel()

    accepted = np.isfinite(dst)

    if not accepted.any():
        continue

    # Physical overlap areas contributing
    # to accepted destination cells.

    source_overlap = (
        weights[accepted].T
        @ target_area[accepted]
    )

    source_overlap = np.asarray(
        source_overlap
    ).ravel()

    contributing = source_overlap > 0

    assert np.isfinite(
        src[contributing]
    ).all()

    source_integral = np.sum(
        src[contributing].astype(np.float64)
        * source_overlap[contributing]
    )

    target_integral = np.sum(
        dst[accepted].astype(np.float64)
        * target_area[accepted]
    )

    error = (
        target_integral - source_integral
    )

    relative_error = (
        100 * error / source_integral
        if source_integral != 0
        else np.nan
    )

    assert np.isclose(
        source_integral,
        target_integral,
        rtol=1e-6,
        atol=1e-12
    )

    rows.append({
        "date": str(source.time.values[day]),
        "valid_destination_cells": (
            int(accepted.sum())
        ),
        "source_integral_mm_sr": source_integral,
        "target_integral_mm_sr": target_integral,
        "absolute_error_mm_sr": abs(error),
        "relative_error_percent": relative_error
    })

report = pd.DataFrame(rows)

report.to_csv(
    "results/tables/conservation_validation_2020.csv",
    index=False
)

print("Days validated:", len(report))

print(
    "Maximum absolute error:",
    report["absolute_error_mm_sr"].max()
)

print(
    "Maximum relative error (%):",
    report["relative_error_percent"].abs().max()
)

assert len(report) == 366

print("\nACTUAL DATA CONSERVATION: PASS")
