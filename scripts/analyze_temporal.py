from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd
import xarray as xr

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates


ROOT = Path("data/m9/common_grid")
PROCESSED = Path("data/m9/processed")
M9_DOCS = Path("docs/m9")

TABLES = Path("results/m10/tables")
FIGURES = Path("results/m10/figures")
DOCS = Path("docs/m10")

YEARS = range(2015, 2024)

EXPECTED = pd.date_range(
    "2015-01-01",
    "2023-12-31",
    freq="D"
)

LAGS = [
    (-1, "minus1", "D-1"),
    (0, "same", "D"),
    (1, "plus1", "D+1")
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def cell_edges(centers):
    centers = np.asarray(centers, dtype=np.float64)

    require(
        len(centers) >= 2 and np.all(np.diff(centers) > 0),
        "Invalid spatial coordinates"
    )

    edges = np.empty(len(centers) + 1)

    edges[1:-1] = (
        centers[:-1] + centers[1:]
    ) / 2

    edges[0] = (
        centers[0] - (centers[1] - centers[0]) / 2
    )

    edges[-1] = (
        centers[-1] + (centers[-1] - centers[-2]) / 2
    )

    return edges


def cell_areas(lat, lon):

    lat_edges = np.deg2rad(cell_edges(lat))
    lon_edges = np.deg2rad(cell_edges(lon))

    return np.outer(
        np.diff(np.sin(lat_edges)),
        np.diff(lon_edges)
    )


def check_dates(values, expected, label):

    actual = pd.DatetimeIndex(values)

    require(actual.is_unique, f"{label}: duplicate dates")
    require(
        actual.is_monotonic_increasing,
        f"{label}: unsorted dates"
    )

    require(
        np.array_equal(
            actual.values.astype("datetime64[ns]"),
            expected.values.astype("datetime64[ns]")
        ),
        f"{label}: unexpected time coordinates"
    )

    return actual


def build_lag_table(daily):

    dates = daily.index

    result = pd.DataFrame({
        "imd_date": dates,
        "imd_mm": daily.imd_mm.to_numpy()
    })

    for lag, name, label in LAGS:

        source_dates = dates + pd.Timedelta(days=lag)

        result[f"iped_date_{name}"] = source_dates

        result[f"iped_mm_{name}"] = (
            daily.iped_mm.reindex(source_dates).to_numpy()
        )

    columns = [
        "imd_mm",
        "iped_mm_minus1",
        "iped_mm_same",
        "iped_mm_plus1"
    ]

    result["used_for_all_lags"] = (
        np.isfinite(result[columns]).all(axis=1)
    )

    return result


def test_lag_alignment():

    for start in ["2019-12-29", "2020-02-26"]:

        dates = pd.date_range(start, periods=7)

        daily = pd.DataFrame({
            "imd_mm": np.arange(7, dtype=float),
            "iped_mm": np.arange(7, dtype=float) + 10
        }, index=dates)

        aligned = build_lag_table(daily)

        require(
            aligned.used_for_all_lags.sum() == 5,
            "Synthetic sample count failed"
        )

        require(
            np.isnan(aligned.iped_mm_minus1.iloc[0]),
            "Previous-day boundary failed"
        )

        require(
            np.isnan(aligned.iped_mm_plus1.iloc[-1]),
            "Next-day boundary failed"
        )

        require(
            aligned.iped_mm_minus1.iloc[3] == 12
            and aligned.iped_mm_same.iloc[3] == 13
            and aligned.iped_mm_plus1.iloc[3] == 14,
            "Lag direction failed"
        )

        daily.loc[dates[3], "iped_mm"] = np.nan

        aligned = build_lag_table(daily)

        require(
            aligned.used_for_all_lags.sum() == 2,
            "Shared missing-date sample failed"
        )

    print("Synthetic lag alignment tests: PASS")


def inspect_raw_metadata():

    manifest = pd.read_csv(M9_DOCS / "data_manifest.csv")

    require(
        len(manifest) == 18,
        "Unexpected raw dataset manifest size"
    )

    metadata = []

    for row in manifest.itertuples(index=False):

        path = Path(row.file)

        with xr.open_dataset(
            path,
            decode_times=False,
            mask_and_scale=False
        ) as ds:

            candidates = [
                name for name in ds.variables
                if name.lower() == "time"
                or ds[name].attrs.get("axis") == "T"
                or ds[name].attrs.get("standard_name") == "time"
            ]

            require(
                len(candidates) > 0,
                f"No time coordinate found: {path}"
            )

            time = ds[candidates[0]]

            metadata.append({
                "dataset": row.dataset,
                "year": int(row.year),
                "file": str(path),
                "global_attributes": dict(ds.attrs),
                "time_attributes": dict(time.attrs),
                "time_first": str(time.values.flat[0]),
                "time_last": str(time.values.flat[-1]),
                "time_bounds_variable": time.attrs.get("bounds"),
                "rainfall_attributes": {
                    name: dict(ds[name].attrs)
                    for name in ds.data_vars
                }
            })

    return metadata


def main():

    print("=" * 70)
    print("M10 - DATE ALIGNMENT AND TEMPORAL VALIDATION")
    print("=" * 70)

    test_lag_alignment()

    protected = (
        sorted(ROOT.glob("*.nc"))
        + sorted(M9_DOCS.glob("*"))
    )

    protected = [p for p in protected if p.is_file()]

    original_hashes = {
        path: checksum(path) for path in protected
    }

    raw_metadata = inspect_raw_metadata()

    # Load and validate the fixed spatial mask.
    with xr.open_dataset(
        ROOT / "common_masks_2015_2023.nc"
    ) as ds:

        lat = ds.lat.values.copy()
        lon = ds.lon.values.copy()

        complete = (
            ds.common_complete_mask
            .transpose("lat", "lon").values == 1
        )

        ever = (
            ds.common_ever_valid
            .transpose("lat", "lon").values == 1
        )

        stored_counts = (
            ds.common_valid_days
            .transpose("lat", "lon").values.copy()
        )

    require(
        np.array_equal(complete, stored_counts == len(EXPECTED)),
        "Complete mask inconsistency"
    )

    require(
        np.array_equal(ever, stored_counts > 0),
        "Ever-valid mask inconsistency"
    )

    require(complete.any(), "Complete spatial mask is empty")

    areas = cell_areas(lat, lon)

    weights = areas[complete]
    weights = weights / weights.sum()

    complete_cells = int(complete.sum())
    ever_cells = int(ever.sum())

    cell_retention = 100 * complete_cells / ever_cells

    area_retention = (
        100 * areas[complete].sum() / areas[ever].sum()
    )

    coverage = pd.DataFrame([{
        "ever_valid_cells": ever_cells,
        "complete_period_cells": complete_cells,
        "excluded_cells": ever_cells - complete_cells,
        "cell_retention_percent": cell_retention,
        "area_retention_percent": area_retention,
        "complete_area_sr": areas[complete].sum(),
        "ever_valid_area_sr": areas[ever].sum()
    }])

    print("Fixed spatial cells:", complete_cells)
    print(f"Area retention: {area_retention:.4f}%")

    daily_frames = []

    reconstructed_counts = np.zeros(
        complete.shape,
        dtype=np.int64
    )

    # Independently verify each annual dataset and compute
    # daily area-weighted rainfall using constant weights.
    for year in YEARS:

        expected = pd.date_range(
            f"{year}-01-01",
            f"{year}-12-31",
            freq="D"
        )

        for prefix in ["iped_mean", "imd_full"]:

            with xr.open_dataset(
                PROCESSED / f"{prefix}_{year}.nc"
            ) as source:

                check_dates(
                    source.time.values,
                    expected,
                    f"{prefix}_{year}"
                )

        path = ROOT / f"rainfall_common_{year}.nc"

        with xr.open_dataset(path) as ds:

            dates = check_dates(
                ds.time.values,
                expected,
                path.name
            )

            require(
                np.array_equal(ds.lat.values, lat)
                and np.array_equal(ds.lon.values, lon),
                f"{year}: spatial grid mismatch"
            )

            require(
                ds.iped_rainfall.attrs.get("units") == "mm"
                and ds.imd_rainfall.attrs.get("units") == "mm",
                f"{year}: rainfall unit mismatch"
            )

            iped = ds.iped_rainfall.transpose(
                "time", "lat", "lon"
            ).values

            imd = ds.imd_rainfall.transpose(
                "time", "lat", "lon"
            ).values

            # Independent validity masks.
            iped_valid = np.isfinite(iped) & (iped >= 0)
            imd_valid = np.isfinite(imd) & (imd >= 0)

            paired_valid = iped_valid & imd_valid

            recorded_mask = (
                ds.common_valid
                .transpose("time", "lat", "lon").values == 1
            )

            require(
                np.array_equal(paired_valid, recorded_mask),
                f"{year}: recorded paired mask mismatch"
            )

            reconstructed_counts += paired_valid.sum(axis=0)

            iped_fixed = iped[:, complete].astype(np.float64)
            imd_fixed = imd[:, complete].astype(np.float64)

            require(
                np.isfinite(iped_fixed).all()
                and np.isfinite(imd_fixed).all()
                and (iped_fixed >= 0).all()
                and (imd_fixed >= 0).all(),
                f"{year}: invalid fixed-mask rainfall"
            )

            # Constant geographical denominator for both datasets.
            iped_mean = iped_fixed @ weights
            imd_mean = imd_fixed @ weights

            daily_frames.append(
                pd.DataFrame({
                    "iped_mm": iped_mean,
                    "imd_mm": imd_mean
                }, index=dates)
            )

            print(f"{year}: {len(dates)} daily means completed")

    require(
        np.array_equal(reconstructed_counts, stored_counts),
        "Reconstructed multi-year validity counts mismatch"
    )

    daily = pd.concat(daily_frames)

    daily.index.name = "date"

    check_dates(daily.index, EXPECTED, "Multi-year series")

    aligned = build_lag_table(daily)

    sample = aligned.loc[
        aligned.used_for_all_lags
    ].copy()

    require(
        len(sample) == len(EXPECTED) - 2,
        "Unexpected common lag sample size"
    )

    require(
        sample.imd_date.iloc[0] == pd.Timestamp("2015-01-02")
        and sample.imd_date.iloc[-1] == pd.Timestamp("2023-12-30"),
        "Lag comparison date boundaries are incorrect"
    )

    rows = []

    for lag, name, label in LAGS:

        x = sample.imd_mm.to_numpy()
        y = sample[f"iped_mm_{name}"].to_numpy()

        require(
            np.std(x) > 0 and np.std(y) > 0,
            f"Constant rainfall series for lag {label}"
        )

        correlation = float(np.corrcoef(x, y)[0, 1])

        rows.append({
            "lag_days": lag,
            "iped_date": label,
            "pearson_r": correlation,
            "valid_pairs": len(sample)
        })

    correlations = pd.DataFrame(rows)

    correlations["rank"] = (
        correlations.pearson_r.rank(
            ascending=False,
            method="min"
        ).astype(int)
    )

    r = dict(zip(
        correlations.lag_days,
        correlations.pearson_r
    ))

    correlations["difference_from_same_day"] = (
        correlations.pearson_r - r[0]
    )

    best = correlations.loc[
        correlations.pearson_r.idxmax()
    ]

    margin = r[0] - max(r[-1], r[1])

    if margin > 1e-12:
        interpretation = (
            "Same-day correlation is numerically highest. "
            "This supports same-date temporal alignment "
            "on the fixed common geographical domain."
        )
    elif abs(margin) <= 1e-12:
        interpretation = (
            "Same-day correlation is effectively tied "
            "with the best adjacent-day correlation "
            "at numerical precision."
        )
    else:
        interpretation = (
            "An adjacent-day correlation is numerically higher. "
            "This requires further scientific investigation; "
            "it does not authorize shifting the datasets."
        )

    # Verify M9 source integrity before saving M10 outputs.
    for path, original_hash in original_hashes.items():
        require(
            checksum(path) == original_hash,
            f"M9 input changed: {path}"
        )

    for directory in [TABLES, FIGURES, DOCS]:
        directory.mkdir(parents=True, exist_ok=True)

    daily.to_csv(TABLES / "daily_rainfall_series.csv")

    aligned.to_csv(
        TABLES / "temporal_lag_comparison.csv",
        index=False
    )

    correlations.to_csv(
        TABLES / "temporal_lag_correlations.csv",
        index=False
    )

    coverage.to_csv(
        TABLES / "spatial_coverage_summary.csv",
        index=False
    )

    # Figure 1: original date labels.
    fig, ax = plt.subplots(figsize=(15, 5))

    ax.plot(
        daily.index, daily.iped_mm,
        label="IPED", color="#2563eb",
        linewidth=0.7, alpha=0.85
    )

    ax.plot(
        daily.index, daily.imd_mm,
        label="IMD", color="#d97706",
        linewidth=0.7, alpha=0.85
    )

    ax.set_title(
        "Area-weighted daily rainfall: IPED vs IMD (2015-2023)"
    )

    ax.set_ylabel("Daily rainfall (mm)")
    ax.set_xlabel("Original calendar date")

    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    ax.legend()
    ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        FIGURES / "daily_rainfall_comparison.png",
        dpi=300
    )

    plt.close(fig)

    # Figure 2: correlations using an identical sample.
    fig, ax = plt.subplots(figsize=(7, 5))

    values = correlations.pearson_r.to_numpy()

    colors = [
        "#2563eb" if lag != 0 else "#16a34a"
        for lag in correlations.lag_days
    ]

    bars = ax.bar(
        correlations.iped_date,
        values,
        color=colors,
        width=0.55
    )

    ax.bar_label(
        bars,
        labels=[f"{v:.6f}" for v in values],
        padding=5
    )

    ax.set_ylim(-1.08, 1.12)
    ax.axhline(0, color="black", linewidth=0.7)

    ax.set_title(
        f"Temporal lag correlations (n = {len(sample):,})"
    )

    ax.set_xlabel("IPED date relative to IMD day D")
    ax.set_ylabel("Pearson correlation coefficient")
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        FIGURES / "temporal_lag_correlations.png",
        dpi=300
    )

    plt.close(fig)

    metadata_report = (
        "# M10 Temporal Metadata Review\n\n"
        "## Calendar conventions\n\n"
        "- Study period: 2015-2023.\n"
        "- Original daily date labels preserved.\n"
        "- IMD documented observation window ends at "
        "08:30 IST (03:00 UTC).\n"
        "- Exact IPED physical accumulation window remains "
        "unconfirmed pending review of source metadata.\n"
        "- Different encoded reference epochs do not "
        "imply different calendar dates.\n\n"
        "## References\n\n"
        "- https://zenodo.org/records/15618220\n"
        "- https://doi.org/10.1038/s41597-025-04474-2\n"
        "- https://api.imd.gov.in/public/api_reference.html\n"
        "- https://developers.google.com/earth-engine/"
        "datasets/catalog/IMD_RAINFALL\n\n"
        "## Original source-file metadata\n\n"
        "```json\n"
        + json.dumps(raw_metadata, indent=2, default=str)
        + "\n```\n"
    )

    (DOCS / "temporal_metadata_review.md").write_text(
        metadata_report,
        encoding="utf-8"
    )

    report = [
        "# M10 Date Alignment Validation",
        "",
        "## Scientific methodology",
        "",
        "- First-order conservative M9 outputs reused.",
        "- Fixed complete-period spatial mask.",
        "- Spherical cell-area weighted daily rainfall.",
        "- Original dates retained.",
        "- Explicit calendar-date lookups for all three lags.",
        "- No wraparound or rainfall imputation.",
        "- Identical temporal sample across all correlations.",
        "",
        "## Spatial and temporal coverage",
        "",
        f"- Complete spatial cells: {complete_cells:,}",
        f"- Ever-valid spatial cells: {ever_cells:,}",
        f"- Cell retention: {cell_retention:.4f}%",
        f"- Spherical area retention: {area_retention:.4f}%",
        f"- Daily series records: {len(daily):,}",
        f"- Common lag samples: {len(sample):,}",
        "- Comparison period: 2015-01-02 to 2023-12-30.",
        "",
        "## Pearson correlations",
        "",
        "| Comparison | Pearson r | Valid pairs |",
        "|---|---:|---:|"
    ]

    for row in correlations.itertuples(index=False):
        report.append(
            f"| IMD D vs IPED {row.iped_date} | "
            f"{row.pearson_r:.8f} | {row.valid_pairs} |"
        )

    report.extend([
        "",
        f"Highest numerical correlation: IPED {best.iped_date}.",
        f"Same-day minus previous-day r: {r[0] - r[-1]:.8f}.",
        f"Same-day minus next-day r: {r[0] - r[1]:.8f}.",
        f"Same-day margin over best adjacent lag: {margin:.8f}.",
        "",
        "## Interpretation",
        "",
        interpretation,
        "",
        "## Limitations",
        "",
        "- Area retention refers to the overlapping "
        "ever-valid domain, not all geographical India.",
        "- Nationally aggregated correlations may conceal "
        "regional differences in event timing.",
        "- Seasonal cycles and serial dependence can "
        "increase correlations at adjacent lags.",
        "- Correlation differences are descriptive; no "
        "formal statistical significance claim is made.",
        "- Date-label agreement cannot independently prove "
        "identical physical rainfall accumulation windows.",
        "- No original rainfall dates were changed.",
        "",
        "## Implementation validation",
        "",
        "- Synthetic year-boundary and leap-day checks: PASS.",
        "- Synthetic lag-direction and missing-sample checks: PASS.",
        "- Annual source calendars: PASS.",
        "- Annual common-grid coordinates: PASS.",
        "- Reconstructed spatial validity masks: PASS.",
        "- Fixed-mask finite rainfall: PASS.",
        "- Shared temporal comparison sample: PASS.",
        "- M9 common-grid and documentation SHA-256 checks: PASS.",
        "",
        "Historical pilot Git verification and milestone "
        "closure remain part of M10.6."
    ])

    (DOCS / "date_alignment_validation.md").write_text(
        "\n".join(report) + "\n",
        encoding="utf-8"
    )

    # Console summary.
    print("\n" + "=" * 70)
    print("M10 TEMPORAL ANALYSIS RESULTS")
    print("=" * 70)

    print("Daily records:", len(daily))
    print("Common spatial cells:", complete_cells)
    print("Common comparison dates:", len(sample))

    print("\n", correlations.to_string(index=False))

    print("\nHighest correlation:", best.iped_date)
    print(f"Same-day correlation: {r[0]:.8f}")
    print(f"Same-day margin: {margin:.8f}")

    print("\n" + interpretation)

    print("M9 protected input checksums: PASS")
    print("M10 ANALYSIS COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()
