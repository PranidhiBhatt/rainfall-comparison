
from pathlib import Path

import numpy as np
import xarray as xr


folder = Path("data/processed")

files = {
    "iitd_mean_2020.nc": (366, 304, 293),
    "iitd_sd_2020.nc": (366, 304, 293),
    "imd_full_2020.nc": (366, 129, 135),
    "imd_common_2020.nc": (366, 121, 117)
}

for filename, expected_shape in files.items():

    print(f"\nValidating {filename}")

    with xr.open_dataset(folder / filename) as ds:

        variable = (
            "ensemble_sd"
            if filename == "iitd_sd_2020.nc"
            else "rainfall"
        )

        data = ds[variable]

        assert data.dims == ("time", "lat", "lon")
        assert data.shape == expected_shape
        assert data.attrs["units"] == "mm"

        assert np.all(np.diff(data.lat.values) > 0)
        assert np.all(np.diff(data.lon.values) > 0)

        values = data.values

        assert not np.isinf(values).any()
        assert not (values < 0).any()

        assert np.isfinite(values).any()
        assert np.isnan(values).any()

        assert data.get_index("time").is_unique

        print("Dimension order: PASS")
        print("Grid dimensions: PASS")
        print("Coordinate ordering: PASS")
        print("Units: PASS")
        print("Negative value check: PASS")
        print("Infinite value check: PASS")
        print("Missing value preservation: PASS")
        print("Time uniqueness: PASS")

print("\nALL PREPROCESSING VALIDATIONS PASSED")
