
from pathlib import Path

import numpy as np
import xarray as xr


DATA_DIR = Path("data/raw")


def inspect_file(file):

    print("\n" + "=" * 80)
    print(f"FILE: {file}")
    print(f"SIZE: {file.stat().st_size / 1024**2:.2f} MB")
    print("=" * 80)

    with xr.open_dataset(
        file,
        decode_times=True,
        mask_and_scale=True
    ) as ds:

        print("\n1. DATASET STRUCTURE")
        print(ds)

        print("\n2. DIMENSIONS")

        for name, size in ds.sizes.items():
            print(f"{name}: {size}")

        print("\n3. COORDINATES")

        for name in ds.coords:

            coord = ds[name]

            print(f"\nCoordinate: {name}")
            print(f"Shape: {coord.shape}")
            print(f"Data type: {coord.dtype}")
            print(f"Attributes: {coord.attrs}")

            if coord.ndim == 1 and coord.size > 0:

                values = coord.values

                print(f"First value: {values[0]}")
                print(f"Last value: {values[-1]}")

                if (
                    np.issubdtype(values.dtype, np.number)
                    and len(values) > 1
                ):

                    differences = np.diff(values)

                    print(f"Minimum: {values.min()}")
                    print(f"Maximum: {values.max()}")

                    print(
                        "Median spacing:",
                        np.median(np.abs(differences))
                    )

                    print(
                        "Ascending:",
                        bool(np.all(differences > 0))
                    )

                    print(
                        "Descending:",
                        bool(np.all(differences < 0))
                    )

        print("\n4. DATA VARIABLES")

        for name in ds.data_vars:

            variable = ds[name]

            print(f"\nVariable: {name}")
            print(f"Dimensions: {variable.dims}")
            print(f"Shape: {variable.shape}")
            print(f"Data type: {variable.dtype}")
            print(f"Attributes: {variable.attrs}")

            print(
                "Fill value:",
                variable.encoding.get("_FillValue")
            )

            print(
                "Missing value:",
                variable.encoding.get("missing_value")
            )

            if not np.issubdtype(
                variable.dtype, np.number
            ):
                continue

            # Inspect a small sample to avoid loading
            # the complete multi-year dataset.

            sample = variable

            for dim in variable.dims:
                if dim.lower() == "time":
                    sample = sample.isel(
                        {dim: slice(0, 7)}
                    )

            values = sample.values

            valid = np.isfinite(values)
            valid_values = values[valid]

            print("\nSample statistics:")
            print(f"Sample shape: {values.shape}")
            print(f"Total values: {values.size}")
            print(f"Valid values: {valid.sum()}")
            print(f"Invalid values: {(~valid).sum()}")

            if valid_values.size > 0:

                print(f"Minimum: {valid_values.min():.6f}")
                print(f"Maximum: {valid_values.max():.6f}")
                print(f"Mean: {valid_values.mean():.6f}")
                print(f"SD: {valid_values.std():.6f}")

                print(
                    "Negative values:",
                    (valid_values < 0).sum()
                )

                print(
                    "Zero values:",
                    (valid_values == 0).sum()
                )

        print("\n5. GLOBAL ATTRIBUTES")

        for name, value in ds.attrs.items():
            print(f"{name}: {value}")


def main():

    files = sorted(
        file for file in DATA_DIR.rglob("*")
        if file.is_file()
        and file.suffix.lower() in (
            ".nc", ".nc4", ".netcdf"
        )
    )

    if not files:
        print("No NetCDF files found.")
        return

    print(f"Found {len(files)} NetCDF files.")

    # Inspect one representative file per dataset folder.
    inspected_folders = set()

    for file in files:

        if file.parent in inspected_folders:
            continue

        try:
            inspect_file(file)
            inspected_folders.add(file.parent)

        except Exception as error:
            print(f"ERROR inspecting {file}: {error}")

    print("\nDATA INSPECTION COMPLETE")


if __name__ == "__main__":
    main()
