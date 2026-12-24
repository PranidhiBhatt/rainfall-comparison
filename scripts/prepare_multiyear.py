from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from regrid import (
    conservative_weights,
    apply_weights,
    cell_areas,
    TOLERANCE,
)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUTPUT = ROOT / "data/m9"
DOCS = ROOT / "docs/m9"

YEARS = range(2015, 2024)
EXPECTED_DAYS = 3287

RTOL = 1e-6
ATOL = 1e-12


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expected_dates(year):
    return pd.date_range(
        f"{year}-01-01",
        f"{year}-12-31",
        freq="D",
    ).values


def preprocess(path, variable, year, resolution, rename=None):

    with xr.open_dataset(
        path,
        decode_times=True,
        mask_and_scale=True,
    ) as ds:

        if rename:
            ds = ds.rename(rename)

        data = (
            ds[variable]
            .transpose("time", "lat", "lon")
            .sortby("time")
            .sortby("lat")
            .sortby("lon")
            .load()
        )

    for coord in ("time", "lat", "lon"):
        require(
            data.get_index(coord).is_unique,
            f"{path.name}: duplicate {coord}",
        )

    require(
        data.attrs.get("units") == "mm",
        f"{path.name}: unexpected units",
    )

    require(
        np.array_equal(
            data.time.values,
            expected_dates(year),
        ),
        f"{path.name}: invalid calendar coverage",
    )

    for coord in ("lat", "lon"):
        values = data[coord].values

        require(
            np.isfinite(values).all()
            and np.allclose(
                np.diff(values),
                resolution,
                atol=1e-5,
                rtol=0,
            ),
            f"{path.name}: invalid {coord} spacing",
        )

    values = data.values

    negatives = int(
        np.count_nonzero(
            np.isfinite(values) & (values < 0)
        )
    )
    infinities = int(np.isinf(values).sum())

    data = data.where(
        np.isfinite(data) & (data >= 0)
    ).astype("float32")

    data = data.rename("rainfall")

    data.attrs.pop("grid_mapping", None)
    data.attrs["units"] = "mm"

    require(
        np.isfinite(data.values).any(),
        f"{path.name}: no valid rainfall",
    )

    print(
        f"{path.name}: {data.shape}, "
        f"negative={negatives}, "
        f"infinite={infinities}"
    )

    return data, negatives, infinities


def same_grid(first, second):
    return all(
        np.array_equal(
            first[coord].values,
            second[coord].values,
        )
        for coord in ("lat", "lon")
    )


def save_dataset(ds, path):

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    encoding = {
        name: {
            "zlib": True,
            "complevel": 4,
        }
        for name in ds.data_vars
    }

    temp = path.with_suffix(".tmp")

    ds.to_netcdf(
        temp,
        engine="netcdf4",
        encoding=encoding,
    )

    temp.replace(path)

    print("Saved:", path.relative_to(ROOT))


def validate_conservation(
    source,
    target,
    result,
    pair_mask,
    weights,
):

    target_area = cell_areas(
        target.lat.values,
        target.lon.values,
    ).ravel()

    rows = []

    for day in range(source.sizes["time"]):

        src = source.values[day].ravel()
        dst = result.values[day].ravel()
        accepted = pair_mask[day].ravel()

        require(
            accepted.any(),
            f"No common observations on "
            f"{source.time.values[day]}",
        )

        source_overlap = np.asarray(
            weights[accepted].T
            @ target_area[accepted]
        ).ravel()

        contributing = source_overlap > 0

        require(
            np.isfinite(src[contributing]).all(),
            "Invalid contributing rainfall",
        )

        source_integral = np.sum(
            src[contributing].astype("float64")
            * source_overlap[contributing]
        )

        target_integral = np.sum(
            dst[accepted].astype("float64")
            * target_area[accepted]
        )

        error = target_integral - source_integral

        require(
            np.isclose(
                source_integral,
                target_integral,
                rtol=RTOL,
                atol=ATOL,
            ),
            f"Conservation failed: "
            f"{source.time.values[day]}",
        )

        relative_error = (
            100 * error / source_integral
            if source_integral != 0
            else np.nan
        )

        rows.append({
            "date": str(
                source.time.values[day]
            )[:10],
            "valid_cells": int(accepted.sum()),
            "source_integral_mm_sr": source_integral,
            "target_integral_mm_sr": target_integral,
            "absolute_error_mm_sr": abs(error),
            "relative_error_percent": relative_error,
            "status": "PASS",
        })

    return rows


def check_pilot(result, target):

    path = (
        ROOT / "data/regridded"
        / "iitd_conservative_2020.nc"
    )

    with xr.open_dataset(path) as ds:
        historical = ds["rainfall"].load()

    current = result.where(target.notnull())

    current, historical = xr.align(
        current,
        historical,
        join="exact",
    )

    require(
        np.array_equal(
            np.isfinite(current.values),
            np.isfinite(historical.values),
        ),
        "2020 validity mask differs from pilot",
    )

    require(
        np.allclose(
            current.values,
            historical.values,
            equal_nan=True,
            rtol=1e-6,
            atol=1e-6,
        ),
        "2020 rainfall differs from pilot",
    )

    print("2020 pilot regression: PASS")


def main():

    manifest = DOCS / "data_manifest.csv"

    require(
        manifest.is_file(),
        "Complete M9.2 provenance registration first",
    )

    registry = pd.read_csv(manifest)

    expected_pairs = {
        (dataset, year)
        for dataset in ("IPED", "IMD")
        for year in YEARS
    }

    require(
        len(registry) == 18
        and set(zip(
            registry["dataset"],
            registry["year"],
        )) == expected_pairs,
        "Incomplete provenance manifest",
    )

    DOCS.mkdir(parents=True, exist_ok=True)

    summaries = []
    conservation = []
    all_dates = []

    source_grid = None
    imd_grid = None
    target_grid = None
    weights = None
    valid_count = None

    for year in YEARS:

        print("\n" + "=" * 60)
        print("PROCESSING YEAR:", year)
        print("=" * 60)

        source, src_neg, src_inf = preprocess(
            RAW / "iitd/mean" / f"IPED_mean_{year}.nc",
            "pcp",
            year,
            0.1,
        )

        imd, imd_neg, imd_inf = preprocess(
            RAW / "imd" / f"RF25_ind{year}_rfp25.nc",
            "RAINFALL",
            year,
            0.25,
            rename={
                "TIME": "time",
                "LATITUDE": "lat",
                "LONGITUDE": "lon",
            },
        )

        # Preserve the historical centre-based
        # geographical overlap convention.
        target = imd.sel(
            lat=slice(
                float(source.lat.min()),
                float(source.lat.max()),
            ),
            lon=slice(
                float(source.lon.min()),
                float(source.lon.max()),
            ),
        )

        require(
            np.array_equal(
                source.time.values,
                target.time.values,
            ),
            f"{year}: date alignment failure",
        )

        if weights is None:

            source_grid = source.isel(time=0).copy()
            imd_grid = imd.isel(time=0).copy()
            target_grid = target.isel(time=0).copy()

            weights = conservative_weights(
                source,
                target,
            )

            valid_count = np.zeros(
                (
                    target.sizes["lat"],
                    target.sizes["lon"],
                ),
                dtype=np.int32,
            )

            print("Conservative weights constructed")

        else:

            require(
                same_grid(source, source_grid)
                and same_grid(imd, imd_grid)
                and same_grid(target, target_grid),
                f"{year}: grid coordinates changed",
            )

            print("Reusing conservative weights")

        result, support = apply_weights(
            source,
            target,
            weights,
        )

        pair_mask = (
            np.isfinite(result.values)
            & np.isfinite(target.values)
        )

        require(
            not np.isinf(result.values).any()
            and not (result.values < 0).any(),
            f"{year}: invalid regridded values",
        )

        if year == 2020:
            check_pilot(result, target)

        yearly_conservation = validate_conservation(
            source,
            target,
            result,
            pair_mask,
            weights,
        )

        conservation.extend(yearly_conservation)

        result.attrs.update({
            "units": "mm",
            "method": "First-order spherical conservative",
            "valid_support_tolerance": TOLERANCE,
        })

        target.attrs["units"] = "mm"

        common = xr.Dataset({
            "iped_rainfall": result,
            "imd_rainfall": target,
            "common_valid": (
                ("time", "lat", "lon"),
                pair_mask.astype("uint8"),
            ),
            "valid_weight_fraction": support,
        })

        common.attrs.update({
            "year": year,
            "missing_value_policy":
                "NaN; no rainfall imputation",
            "common_mask_policy":
                "Both datasets valid on the same date",
            "temporal_policy":
                "Original decoded dates; no date shifting",
        })

        save_dataset(
            source.to_dataset(),
            OUTPUT / "processed"
            / f"iped_mean_{year}.nc",
        )

        save_dataset(
            imd.to_dataset(),
            OUTPUT / "processed"
            / f"imd_full_{year}.nc",
        )

        common_path = (
            OUTPUT / "common_grid"
            / f"rainfall_common_{year}.nc"
        )

        save_dataset(common, common_path)

        with xr.open_dataset(common_path) as saved:
            require(
                np.array_equal(
                    saved.time.values,
                    expected_dates(year),
                )
                and same_grid(saved, target),
                f"{year}: saved grid/date mismatch",
            )

            require(
                np.array_equal(
                    saved["common_valid"].values,
                    pair_mask,
                ),
                f"{year}: saved mask mismatch",
            )

        valid_count += pair_mask.sum(
            axis=0,
            dtype=np.int32,
        )

        all_dates.extend(
            pd.DatetimeIndex(source.time.values)
        )

        imd_valid = int(
            np.isfinite(target.values).sum()
        )

        paired = int(pair_mask.sum())

        summaries.append({
            "year": year,
            "days": source.sizes["time"],
            "target_latitudes": target.sizes["lat"],
            "target_longitudes": target.sizes["lon"],
            "paired_observations": paired,
            "valid_imd_observations": imd_valid,
            "paired_coverage_percent":
                100 * paired / imd_valid,
            "iped_removed_negatives": src_neg,
            "iped_removed_infinities": src_inf,
            "imd_removed_negatives": imd_neg,
            "imd_removed_infinities": imd_inf,
            "conservation_days_passed":
                len(yearly_conservation),
        })

        print(
            f"{year}: "
            f"{source.sizes['time']} days, "
            f"{paired:,} paired observations, "
            "conservation PASS"
        )

    expected = pd.date_range(
        "2015-01-01",
        "2023-12-31",
        freq="D",
    )

    require(
        len(expected) == EXPECTED_DAYS
        and pd.DatetimeIndex(all_dates).equals(expected),
        "Multi-year calendar validation failed",
    )

    require(
        len(conservation) == EXPECTED_DAYS,
        "Incomplete conservation validation",
    )

    # Preserve coverage information so that the
    # final spatial mask policy remains explicit.
    masks = xr.Dataset(
        {
            "common_valid_days": (
                ("lat", "lon"),
                valid_count,
            ),
            "common_ever_valid": (
                ("lat", "lon"),
                (valid_count > 0).astype("uint8"),
            ),
            "common_complete_mask": (
                ("lat", "lon"),
                (
                    valid_count == EXPECTED_DAYS
                ).astype("uint8"),
            ),
        },
        coords={
            "lat": target_grid.lat,
            "lon": target_grid.lon,
        },
        attrs={
            "expected_days": EXPECTED_DAYS,
            "fixed_mask_policy":
                "Valid on every day in both products",
        },
    )

    save_dataset(
        masks,
        OUTPUT / "common_grid"
        / "common_masks_2015_2023.nc",
    )

    summary_df = pd.DataFrame(summaries)
    conservation_df = pd.DataFrame(conservation)

    summary_df.to_csv(
        DOCS / "processing_summary.csv",
        index=False,
    )

    conservation_df.to_csv(
        DOCS / "conservation_validation.csv",
        index=False,
    )

    print("\n" + "=" * 60)
    print("M9 MULTI-YEAR VALIDATION COMPLETE")
    print("=" * 60)

    print(summary_df.to_string(index=False))

    print("Calendar days:", len(all_dates))
    print(
        "Paired observations:",
        int(valid_count.sum()),
    )
    print(
        "Ever-valid cells:",
        int((valid_count > 0).sum()),
    )
    print(
        "Complete-period cells:",
        int((valid_count == EXPECTED_DAYS).sum()),
    )
    print(
        "Conservation days passed:",
        len(conservation),
    )
    print(
        "Maximum absolute relative error (%):",
        conservation_df[
            "relative_error_percent"
        ].abs().max(),
    )
    print("Historical 2020 outputs preserved")
    print("STATUS: PASS")


if __name__ == "__main__":
    main()
