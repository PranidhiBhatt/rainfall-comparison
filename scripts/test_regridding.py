
import numpy as np
import xarray as xr

from regrid import (
    conservative_weights,
    nearest_weights,
    idw_weights,
    bilinear_regrid,
    apply_weights,
    cell_areas
)


def make_data(lat, lon, values):

    return xr.DataArray(
        np.asarray(values, dtype=np.float64)[None],
        dims=("time", "lat", "lon"),
        coords={
            "time": [np.datetime64("2020-01-01")],
            "lat": lat,
            "lon": lon
        }
    )


source_lat = np.arange(0.05, 1.0, 0.1)
source_lon = np.arange(0.05, 1.0, 0.1)

target_lat = np.arange(0.125, 1.0, 0.25)
target_lon = np.arange(0.125, 1.0, 0.25)

source = make_data(
    source_lat,
    source_lon,
    np.full((10, 10), 20.0)
)

target = make_data(
    target_lat,
    target_lon,
    np.zeros((4, 4))
)


# TEST 1: Constant rainfall preservation

for name, builder in [
    ("conservative", conservative_weights),
    ("nearest", nearest_weights),
    ("idw", idw_weights)
]:

    weights = builder(source, target)

    result, coverage = apply_weights(
        source, target, weights
    )

    assert np.allclose(
        result.values, 20.0
    )

    assert np.allclose(
        coverage.values, 1.0
    )

    print(name, "constant field: PASS")


result = bilinear_regrid(source, target)

assert np.allclose(result.values, 20.0)

print("bilinear constant field: PASS")


# TEST 2: Zero rainfall preservation

zero = source * 0

for name, builder in [
    ("conservative", conservative_weights),
    ("nearest", nearest_weights),
    ("idw", idw_weights)
]:

    result, _ = apply_weights(
        zero, target,
        builder(zero, target)
    )

    assert np.allclose(result.values, 0)

    print(name, "zero field: PASS")

assert np.allclose(
    bilinear_regrid(zero, target).values,
    0
)

print("bilinear zero field: PASS")


# TEST 3: Conservation of integrated rainfall

values = np.arange(
    100, dtype=float
).reshape(10, 10)

variable = make_data(
    source_lat, source_lon, values
)

result, _ = apply_weights(
    variable,
    target,
    conservative_weights(variable, target)
)

source_integral = np.sum(
    variable.values[0]
    * cell_areas(source_lat, source_lon)
)

target_integral = np.sum(
    result.values[0]
    * cell_areas(target_lat, target_lon)
)

assert np.isclose(
    source_integral,
    target_integral,
    rtol=1e-6,
    atol=0
)

print("Conservative area integral: PASS")


# TEST 4: Bilinear linear-field reproduction

lat, lon = np.meshgrid(
    source_lat,
    source_lon,
    indexing="ij"
)

linear = make_data(
    source_lat,
    source_lon,
    2 * lat + 3 * lon + 5
)

result = bilinear_regrid(linear, target)

lat, lon = np.meshgrid(
    target_lat,
    target_lon,
    indexing="ij"
)

expected = 2 * lat + 3 * lon + 5

assert np.allclose(
    result.values[0], expected
)

print("Bilinear linear field: PASS")


# TEST 5: Missing values are not rainfall zeros

missing = source.copy()

missing.values[0, 0, 0] = np.nan

result, coverage = apply_weights(
    missing,
    target,
    conservative_weights(missing, target)
)

assert np.isnan(result.values[0, 0, 0])

assert coverage.values[0, 0, 0] < 1

print("Missing data preservation: PASS")


# TEST 6: All-missing source

missing = source * np.nan

for name, builder in [
    ("conservative", conservative_weights),
    ("nearest", nearest_weights),
    ("idw", idw_weights)
]:

    result, _ = apply_weights(
        missing,
        target,
        builder(missing, target)
    )

    assert np.isnan(result.values).all()

    print(name, "all-missing field: PASS")

assert np.isnan(
    bilinear_regrid(missing, target).values
).all()

print("bilinear all-missing field: PASS")

print("\nALL SYNTHETIC REGRIDDING TESTS PASSED")
