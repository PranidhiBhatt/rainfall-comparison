
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr


YEAR = 2020

RAW = Path("data/raw")
OUTPUT = Path("data/processed")

OUTPUT.mkdir(parents=True, exist_ok=True)


def preprocess(path, variable, output_name, rename=None):

    print("\n" + "=" * 70)
    print(f"Processing: {path.name}")
    print("=" * 70)

    with xr.open_dataset(
        path,
        decode_times=True,
        mask_and_scale=True
    ) as ds:

        if rename:
            ds = ds.rename(rename)

        data = ds[variable]

        # Standardize dimension order
        data = data.transpose("time", "lat", "lon")

        # Sort coordinates
        data = data.sortby("time")
        data = data.sortby("lat")
        data = data.sortby("lon")

        # Validate coordinate uniqueness
        for coord in ["time", "lat", "lon"]:
            assert data.get_index(coord).is_unique, (
                f"Duplicate coordinates: {coord}"
            )

        # Validate rainfall units
        assert data.attrs.get("units") == "mm", (
            "Unexpected measurement units"
        )

        # Load one year into memory
        data = data.load()

        values = data.values

        print("Original shape:", data.shape)

        print(
            "Original missing values:",
            np.isnan(values).sum()
        )

        print(
            "Negative values:",
            (values < 0).sum()
        )

        print(
            "Infinite values:",
            np.isinf(values).sum()
        )

        # Remove invalid values without replacing
        # missing observations with zero
        data = data.where(
            np.isfinite(data) & (data >= 0)
        )

        # Standardize variable name
        data = data.rename(output_name)

        # Remove stale grid mapping references
        data.attrs.pop("grid_mapping", None)
        data.attrs["units"] = "mm"

        # Validate complete daily time coverage
        expected_dates = pd.date_range(
            f"{YEAR}-01-01",
            f"{YEAR}-12-31",
            freq="D"
        )

        assert np.array_equal(
            data.time.values,
            expected_dates.values
        ), "Unexpected or missing dates"

        valid = np.isfinite(data.values)

        print("Processed shape:", data.shape)
        print("Valid observations:", valid.sum())
        print("Missing observations:", (~valid).sum())

        print(
            "Valid percentage:",
            round(100 * valid.mean(), 4)
        )

        print(
            "Grid cells with any valid data:",
            valid.any(axis=0).sum()
        )

        print(
            "Grid cells valid on every day:",
            valid.all(axis=0).sum()
        )

        print("Minimum:", float(data.min()))
        print("Maximum:", float(data.max()))

        print("Units:", data.attrs["units"])
        print("Start date:", data.time.values[0])
        print("End date:", data.time.values[-1])

        return data


# -------------------------------------------------
# IIT Delhi ensemble mean
# -------------------------------------------------

iitd = preprocess(
    RAW / "iitd/mean/IPED_mean_2020.nc",
    variable="pcp",
    output_name="rainfall"
)


# -------------------------------------------------
# IIT Delhi ensemble standard deviation
# -------------------------------------------------

iitd_sd = preprocess(
    RAW / "iitd/std/IPED_STD_2020.nc",
    variable="pcp_std",
    output_name="ensemble_sd"
)

iitd_sd.attrs["metadata_warning"] = (
    "Original GeoTransform longitude origin differs "
    "from the ensemble mean file. Explicit coordinates "
    "retained. Spatial uncertainty alignment requires "
    "further verification."
)


# -------------------------------------------------
# IMD rainfall
# -------------------------------------------------

imd = preprocess(
    RAW / "imd/RF25_ind2020_rfp25.nc",
    variable="RAINFALL",
    output_name="rainfall",
    rename={
        "TIME": "time",
        "LATITUDE": "lat",
        "LONGITUDE": "lon"
    }
)


# -------------------------------------------------
# Temporal alignment
# -------------------------------------------------

print("\n" + "=" * 70)
print("TEMPORAL ALIGNMENT")
print("=" * 70)

common_time = np.intersect1d(
    iitd.time.values,
    imd.time.values
)

common_time = np.intersect1d(
    common_time,
    iitd_sd.time.values
)

assert len(common_time) == 366

iitd = iitd.sel(time=common_time)
iitd_sd = iitd_sd.sel(time=common_time)
imd = imd.sel(time=common_time)

print("Common dates:", len(common_time))
print("Temporal alignment: PASS")


# -------------------------------------------------
# Verify spatial resolution
# -------------------------------------------------

for name, data, resolution in [
    ("IITD Mean", iitd, 0.1),
    ("IITD SD", iitd_sd, 0.1),
    ("IMD", imd, 0.25)
]:

    lat_spacing = np.diff(data.lat.values)
    lon_spacing = np.diff(data.lon.values)

    assert np.allclose(lat_spacing, resolution)
    assert np.allclose(lon_spacing, resolution)

    print(f"{name} spatial resolution: PASS")


# -------------------------------------------------
# Compare IITD mean and SD coordinates
# -------------------------------------------------

print("\nIITD MEAN AND SD COORDINATES")

lat_match = np.array_equal(
    iitd.lat.values,
    iitd_sd.lat.values
)

lon_match = np.array_equal(
    iitd.lon.values,
    iitd_sd.lon.values
)

print("Latitude coordinates match:", lat_match)
print("Longitude coordinates match:", lon_match)

mean_valid = np.isfinite(iitd.values)
sd_valid = np.isfinite(iitd_sd.values)

if lat_match and lon_match:

    print(
        "Mean and SD mask disagreements:",
        np.count_nonzero(mean_valid != sd_valid)
    )

print(
    "WARNING: SD GeoTransform discrepancy "
    "requires separate investigation."
)


# -------------------------------------------------
# Identify common geographical extent
# -------------------------------------------------

print("\n" + "=" * 70)
print("COMMON GEOGRAPHICAL EXTENT")
print("=" * 70)

lat_min = max(
    float(iitd.lat.min()),
    float(imd.lat.min())
)

lat_max = min(
    float(iitd.lat.max()),
    float(imd.lat.max())
)

lon_min = max(
    float(iitd.lon.min()),
    float(imd.lon.min())
)

lon_max = min(
    float(iitd.lon.max()),
    float(imd.lon.max())
)

print("Latitude:", lat_min, "to", lat_max)
print("Longitude:", lon_min, "to", lon_max)

# Destination cells whose centers are within
# the IITD coordinate extent

imd_common = imd.sel(
    lat=slice(lat_min, lat_max),
    lon=slice(lon_min, lon_max)
)

print("IMD overlapping shape:", imd_common.shape)

# Keep the complete IITD grid so that source
# cell boundaries are not lost before regridding.


# -------------------------------------------------
# Save processed datasets
# -------------------------------------------------

def save(data, filename):

    path = OUTPUT / filename

    data.to_netcdf(
        path,
        engine="netcdf4",
        encoding={
            data.name: {
                "dtype": "float32",
                "zlib": True,
                "complevel": 4,
                "_FillValue": np.float32(np.nan)
            }
        }
    )

    print("Saved:", path)


save(iitd, "iitd_mean_2020.nc")
save(iitd_sd, "iitd_sd_2020.nc")
save(imd, "imd_full_2020.nc")
save(imd_common, "imd_common_2020.nc")

print("\n" + "=" * 70)
print("PREPROCESSING COMPLETE")
print("=" * 70)
