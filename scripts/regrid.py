
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import xarray as xr

from scipy.sparse import csr_matrix, kron
from scipy.spatial import cKDTree


PROCESSED = Path("data/processed")
OUTPUT = Path("data/regridded")
TABLES = Path("results/tables")

OUTPUT.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)

YEAR = 2020
BATCH_SIZE = 30
TOLERANCE = 1e-8


# ==================================================
# GRID GEOMETRY
# ==================================================

def cell_edges(centers):

    centers = np.asarray(
        centers, dtype=np.float64
    )

    assert len(centers) >= 2
    assert np.all(np.diff(centers) > 0)

    edges = np.empty(len(centers) + 1)

    edges[1:-1] = (
        centers[:-1] + centers[1:]
    ) / 2

    edges[0] = (
        centers[0]
        - (centers[1] - centers[0]) / 2
    )

    edges[-1] = (
        centers[-1]
        + (centers[-1] - centers[-2]) / 2
    )

    return edges


def overlap_matrix(source, target, latitude=False):

    source_edges = cell_edges(source)
    target_edges = cell_edges(target)

    lower = np.maximum(
        target_edges[:-1, None],
        source_edges[None, :-1]
    )

    upper = np.minimum(
        target_edges[1:, None],
        source_edges[None, 1:]
    )

    if latitude:

        overlap = (
            np.sin(np.deg2rad(upper))
            - np.sin(np.deg2rad(lower))
        )

    else:

        overlap = np.deg2rad(
            upper - lower
        )

    overlap = np.where(
        upper > lower,
        overlap,
        0.0
    )

    return csr_matrix(overlap)


def cell_areas(lat, lon):

    lat_edges = np.deg2rad(
        cell_edges(lat)
    )

    lon_edges = np.deg2rad(
        cell_edges(lon)
    )

    lat_factor = np.diff(
        np.sin(lat_edges)
    )

    lon_factor = np.diff(lon_edges)

    return np.outer(
        lat_factor,
        lon_factor
    )


# ==================================================
# ALGORITHM 1: CONSERVATIVE
# ==================================================

def conservative_weights(source, target):

    lat_weights = overlap_matrix(
        source.lat.values,
        target.lat.values,
        latitude=True
    )

    lon_weights = overlap_matrix(
        source.lon.values,
        target.lon.values
    )

    weights = kron(
        lat_weights,
        lon_weights,
        format="csr"
    )

    target_area = cell_areas(
        target.lat.values,
        target.lon.values
    ).ravel()

    weights = weights.multiply(
        1.0 / target_area[:, None]
    ).tocsr()

    return weights


# ==================================================
# SPHERICAL POINT COORDINATES
# ==================================================

def spherical_xyz(lat, lon):

    lat = np.deg2rad(lat)
    lon = np.deg2rad(lon)

    return np.column_stack([
        np.cos(lat) * np.cos(lon),
        np.cos(lat) * np.sin(lon),
        np.sin(lat)
    ])


def spatial_points(data):

    lat, lon = np.meshgrid(
        data.lat.values,
        data.lon.values,
        indexing="ij"
    )

    return spherical_xyz(
        lat.ravel(),
        lon.ravel()
    )


# ==================================================
# ALGORITHM 2: BILINEAR
# ==================================================


def bilinear_regrid(source, target):

    result = source.interp(
        lat=target.lat,
        lon=target.lon,
        method="linear"
    )

    values = result.values

    negative = values[
        np.isfinite(values) & (values < 0)
    ]

    print("\nBilinear numerical diagnostics")
    print("Negative value count:", negative.size)

    if negative.size > 0:

        print("Minimum negative value:", negative.min())
        print("Maximum negative value:", negative.max())

    tolerance = 1e-6

    significant_negative = (
        np.isfinite(values)
        & (values < -tolerance)
    )

    if significant_negative.any():

        raise ValueError(
            "Bilinear interpolation produced "
            "significant negative rainfall. "
            f"Minimum: {np.nanmin(values)}"
        )

    # Correct only negligible floating-point errors.
    # Preserve NaN values.

    result = xr.where(
        (result < 0) & (result >= -tolerance),
        0.0,
        result
    )

    print(
        "Remaining negative values:",
        int((result.values < 0).sum())
    )

    return result



# ==================================================
# ALGORITHM 3: NEAREST NEIGHBOUR
# ==================================================

def nearest_weights(source, target):

    tree = cKDTree(
        spatial_points(source)
    )

    _, indices = tree.query(
        spatial_points(target),
        k=1
    )

    rows = np.arange(len(indices))

    return csr_matrix(
        (
            np.ones(len(indices)),
            (rows, indices)
        ),
        shape=(
            len(indices),
            source.sizes["lat"]
            * source.sizes["lon"]
        )
    )


# ==================================================
# ALGORITHM 4: IDW
# ==================================================

def idw_weights(source, target, k=8, power=2):

    tree = cKDTree(
        spatial_points(source)
    )

    distances, indices = tree.query(
        spatial_points(target),
        k=k
    )

    # Convert spherical chord distances
    # into angular great-circle distances.

    distances = 2 * np.arcsin(
        np.clip(distances / 2, 0, 1)
    )

    weights = np.zeros_like(distances)

    exact = distances[:, 0] < 1e-12

    weights[exact, 0] = 1.0

    nonexact = ~exact

    weights[nonexact] = (
        1.0 / distances[nonexact] ** power
    )

    weights /= weights.sum(
        axis=1,
        keepdims=True
    )

    rows = np.repeat(
        np.arange(len(indices)),
        k
    )

    matrix = csr_matrix(
        (
            weights.ravel(),
            (rows, indices.ravel())
        ),
        shape=(
            len(indices),
            source.sizes["lat"]
            * source.sizes["lon"]
        )
    )

    matrix.eliminate_zeros()

    return matrix


# ==================================================
# APPLY SPARSE REGRIDDING WEIGHTS
# ==================================================

def apply_weights(source, target, weights):

    nt = source.sizes["time"]
    ny = target.sizes["lat"]
    nx = target.sizes["lon"]

    result = np.full(
        (nt, ny, nx),
        np.nan,
        dtype=np.float32
    )

    coverage = np.zeros(
        (nt, ny, nx),
        dtype=np.float32
    )

    for start in range(0, nt, BATCH_SIZE):

        end = min(start + BATCH_SIZE, nt)

        block = source.isel(
            time=slice(start, end)
        ).values

        flat = block.reshape(
            end - start, -1
        )

        valid = np.isfinite(flat)

        # Temporary zero for matrix multiplication.
        # Missing values are still tracked separately.

        filled = np.where(
            valid, flat, 0.0
        ).astype(np.float64)

        numerator = (
            weights @ filled.T
        ).T

        valid_coverage = (
            weights @ valid.astype(
                np.float64
            ).T
        ).T

        # Strict policy: accept only destination
        # values with complete valid support.

        output = np.where(
            valid_coverage >= 1 - TOLERANCE,
            numerator,
            np.nan
        )

        result[start:end] = output.reshape(
            end - start, ny, nx
        )

        coverage[start:end] = (
            valid_coverage.reshape(
                end - start, ny, nx
            )
        )

    coords = {
        "time": source.time,
        "lat": target.lat,
        "lon": target.lon
    }

    rainfall = xr.DataArray(
        result,
        dims=("time", "lat", "lon"),
        coords=coords,
        name="rainfall"
    )

    support = xr.DataArray(
        coverage,
        dims=("time", "lat", "lon"),
        coords=coords,
        name="valid_weight_fraction"
    )

    return rainfall, support


# ==================================================
# VALIDATION AND EXPORT
# ==================================================

def save_result(data, target, method, support=None):

    assert data.dims == (
        "time", "lat", "lon"
    )

    assert np.array_equal(
        data.lat.values,
        target.lat.values
    )

    assert np.array_equal(
        data.lon.values,
        target.lon.values
    )

    assert np.array_equal(
        data.time.values,
        target.time.values
    )

    # Exclude cells without valid IMD reference data.
    data = data.where(target.notnull())

    values = data.values

    assert not np.isinf(values).any()
    assert not (values < 0).any()

    valid = np.isfinite(values)

    assert valid.any()

    data = data.rename("rainfall")

    data.attrs = {
        "units": "mm",
        "regridding_method": method,
        "source_resolution": "0.1 degree",
        "target_resolution": "0.25 degree",
        "missing_data_policy": (
            "Strict valid support and IMD mask"
        )
    }

    ds = data.to_dataset()

    if support is not None:

        ds["valid_weight_fraction"] = support

    path = OUTPUT / f"iitd_{method}_{YEAR}.nc"

    ds.to_netcdf(
        path,
        encoding={
            "rainfall": {
                "dtype": "float32",
                "zlib": True,
                "complevel": 4
            }
        }
    )

    print("Saved:", path)
    print("Shape:", data.shape)
    print("Valid observations:", valid.sum())
    print("Mean:", float(data.mean()))
    print("SD:", float(data.std()))
    print("Maximum:", float(data.max()))

    return {
        "method": method,
        "valid_observations": int(valid.sum()),
        "missing_observations": int(
            values.size - valid.sum()
        ),
        "mean_mm": float(data.mean()),
        "sd_mm": float(data.std()),
        "maximum_mm": float(data.max())
    }


def main():

    with xr.open_dataset(
        PROCESSED / "iitd_mean_2020.nc"
    ) as ds:

        source = ds["rainfall"].load()

    with xr.open_dataset(
        PROCESSED / "imd_common_2020.nc"
    ) as ds:

        target = ds["rainfall"].load()

    assert np.array_equal(
        source.time.values,
        target.time.values
    )

    results = []

    for method in [
        "conservative",
        "bilinear",
        "nearest",
        "idw"
    ]:

        print("\n" + "=" * 65)
        print("METHOD:", method.upper())
        print("=" * 65)

        start = perf_counter()
        support = None

        if method == "conservative":

            weights = conservative_weights(
                source, target
            )

            data, support = apply_weights(
                source, target, weights
            )

        elif method == "bilinear":

            data = bilinear_regrid(
                source, target
            )

        elif method == "nearest":

            weights = nearest_weights(
                source, target
            )

            data, support = apply_weights(
                source, target, weights
            )

        else:

            weights = idw_weights(
                source, target
            )

            data, support = apply_weights(
                source, target, weights
            )

        summary = save_result(
            data, target, method, support
        )

        summary["runtime_seconds"] = (
            perf_counter() - start
        )

        results.append(summary)

        print(
            "Runtime:",
            summary["runtime_seconds"],
            "seconds"
        )

    summary = pd.DataFrame(results)

    summary.to_csv(
        TABLES / "regridding_summary_2020.csv",
        index=False
    )

    print("\nREGRIDDING COMPLETE")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
