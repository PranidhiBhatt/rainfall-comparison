
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


with xr.open_dataset(
    "data/processed/iitd_sd_2020.nc"
) as ds:

    sd = ds["ensemble_sd"].load()

values = sd.values

valid = values[
    np.isfinite(values)
].astype(np.float64)

summary = {
    "parameter": "IITD ensemble uncertainty",
    "valid_observations": valid.size,
    "mean_ensemble_sd_mm": np.mean(valid),
    "median_ensemble_sd_mm": np.median(valid),
    "minimum_ensemble_sd_mm": np.min(valid),
    "maximum_ensemble_sd_mm": np.max(valid),
    "p90_ensemble_sd_mm": np.percentile(valid, 90),
    "p95_ensemble_sd_mm": np.percentile(valid, 95),
    "p99_ensemble_sd_mm": np.percentile(valid, 99),
    "metadata_status": (
        "Provisional: GeoTransform discrepancy"
    )
}

for key, value in summary.items():
    print(f"{key}: {value}")

pd.DataFrame([summary]).to_csv(
    "results/tables/iitd_ensemble_uncertainty.csv",
    index=False
)

print("\nENSEMBLE SUMMARY COMPLETE")
