
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

TABLES = Path("results/tables")
MAPS = Path("results/maps")
PLOTS = Path("results/plots/final")

PLOTS.mkdir(parents=True, exist_ok=True)

METHODS = [
    "conservative",
    "bilinear",
    "nearest",
    "idw"
]

COLORS = {
    "IMD": "black",
    "conservative": "teal",
    "bilinear": "royalblue",
    "nearest": "darkorange",
    "idw": "purple"
}

metrics = pd.read_csv(
    TABLES / "common_performance_2020.csv"
)

descriptive = pd.read_csv(
    TABLES / "common_descriptive_2020.csv"
)


def save(name):

    plt.tight_layout()

    plt.savefig(
        PLOTS / f"{name}.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Generated:", name)


# =========================================
# 1. TAYLOR DIAGRAM
# =========================================

fig = plt.figure(figsize=(9, 8))

ax = fig.add_subplot(
    111, projection="polar"
)

ax.set_thetamin(0)
ax.set_thetamax(90)
ax.set_rlim(0, 1.25)

correlations = np.array([
    0, 0.2, 0.4, 0.6,
    0.7, 0.8, 0.9, 0.95, 1
])

ax.set_xticks(
    np.arccos(correlations)
)

ax.set_xticklabels(
    [str(r) for r in correlations]
)

ax.set_ylabel(
    "Normalized standard deviation"
)

theta, radius = np.meshgrid(
    np.linspace(0, np.pi / 2, 200),
    np.linspace(0, 1.25, 200)
)

crmsd = np.sqrt(
    1 + radius ** 2
    - 2 * radius * np.cos(theta)
)

contours = ax.contour(
    theta,
    radius,
    crmsd,
    levels=[0.25, 0.5, 0.75, 1, 1.25],
    colors="gray",
    linestyles="dashed"
)

ax.clabel(contours, fontsize=8)

ax.plot(
    0, 1, "k*",
    markersize=14,
    label="IMD"
)

markers = ["o", "s", "^", "D"]

for i, row in metrics.iterrows():

    method = row["method"]

    ax.scatter(
        np.arccos(row["pearson_r"]),
        row["sd_ratio"],
        color=COLORS[method],
        marker=markers[i],
        s=90,
        label=method,
        zorder=5
    )

ax.set_title(
    "Normalized Taylor Diagram - 2020",
    pad=25
)

ax.legend(
    loc="upper left",
    bbox_to_anchor=(1.05, 1)
)

save("01_taylor_diagram")


# =========================================
# 2. LOAD COMMON OBSERVATIONS
# =========================================

with xr.open_dataset(
    MAPS / "common_comparison_mask_2020.nc"
) as ds:

    mask = ds[
        "common_valid_mask"
    ].values.astype(bool)

with xr.open_dataset(
    "data/processed/imd_common_2020.nc"
) as ds:

    observed = ds["rainfall"].values[mask]

predictions = {}

for method in METHODS:

    with xr.open_dataset(
        f"data/regridded/iitd_{method}_2020.nc"
    ) as ds:

        predictions[method] = (
            ds["rainfall"].values[mask]
        )

    assert np.isfinite(
        predictions[method]
    ).all()


# =========================================
# 3. SCATTER DENSITY PLOTS
# =========================================

limit = max(
    observed.max(),
    max(p.max() for p in predictions.values())
)

for method, predicted in predictions.items():

    plt.figure(figsize=(7, 7))

    plt.hexbin(
        observed,
        predicted,
        gridsize=100,
        bins="log",
        mincnt=1,
        cmap="viridis",
        extent=(0, limit, 0, limit)
    )

    plt.plot(
        [0, limit],
        [0, limit],
        "r--",
        label="Perfect agreement"
    )

    plt.colorbar(
        label="Observation count (log scale)"
    )

    plt.xlabel("IMD rainfall (mm)")
    plt.ylabel("IITD rainfall (mm)")
    plt.title(f"{method.title()} vs IMD")
    plt.legend()

    save(f"02_scatter_{method}")


# =========================================
# 4. QUANTILE-QUANTILE PLOT
# =========================================

quantiles = np.linspace(
    0, 99.9, 500
)

observed_q = np.percentile(
    observed, quantiles
)

plt.figure(figsize=(8, 7))

for method, predicted in predictions.items():

    predicted_q = np.percentile(
        predicted, quantiles
    )

    plt.plot(
        observed_q,
        predicted_q,
        label=method,
        color=COLORS[method]
    )

qmax = observed_q.max()

plt.plot(
    [0, qmax],
    [0, qmax],
    "k--",
    label="Perfect agreement"
)

plt.xlabel("IMD quantiles (mm)")
plt.ylabel("IITD quantiles (mm)")
plt.title("Rainfall Q-Q Comparison")
plt.legend()
plt.grid(alpha=0.2)

save("03_quantile_comparison")


# =========================================
# 5. RAINFALL DISTRIBUTION
# =========================================

all_values = {
    "IMD": observed,
    **predictions
}

bins = np.array([
    0, 0.1, 1, 2.5, 5, 10,
    20, 50, 100, 200, np.inf
])

labels = [
    "0-0.1", "0.1-1", "1-2.5",
    "2.5-5", "5-10", "10-20",
    "20-50", "50-100",
    "100-200", "200+"
]

distribution = {}

for name, values in all_values.items():

    counts, _ = np.histogram(
        values, bins=bins
    )

    distribution[name] = (
        100 * counts / len(values)
    )

distribution_df = pd.DataFrame(
    distribution,
    index=labels
)

distribution_df.to_csv(
    TABLES / "rainfall_distribution_2020.csv"
)

distribution_df.plot(
    kind="bar",
    figsize=(13, 6),
    color=[
        COLORS[n]
        for n in distribution_df.columns
    ]
)

plt.xlabel("Daily rainfall interval (mm)")
plt.ylabel("Observations (%)")
plt.title("Rainfall Intensity Distribution")
plt.xticks(rotation=30)

save("04_rainfall_distribution")


# =========================================
# 6. EXTREME RAINFALL
# =========================================

plt.figure(figsize=(9, 6))

for name, values in all_values.items():

    thresholds = np.arange(1, 201)

    exceedance = [
        100 * np.mean(values >= t)
        for t in thresholds
    ]

    plt.plot(
        thresholds,
        exceedance,
        label=name,
        color=COLORS[name]
    )

plt.yscale("log")
plt.xlabel("Rainfall threshold (mm)")
plt.ylabel("Exceedance frequency (%)")
plt.title("Extreme Rainfall Exceedance")
plt.legend()
plt.grid(alpha=0.2)

save("05_extreme_exceedance")


# =========================================
# 7. SPATIAL PERFORMANCE MAPS
# =========================================

parameters = [
    "bias",
    "mae",
    "rmse",
    "correlation",
    "predicted_mean",
    "predicted_sd",
    "sd_difference"
]

for parameter in parameters:

    arrays = {}

    for method in METHODS:

        with xr.open_dataset(
            MAPS / f"{method}_performance_2020.nc"
        ) as ds:

            arrays[method] = (
                ds[parameter].load()
            )

    maximum = max(
        float(np.abs(a).max())
        for a in arrays.values()
    )

    if parameter == "correlation":

        vmin, vmax = -1, 1
        cmap = "RdBu_r"

    elif parameter in [
        "bias", "sd_difference"
    ]:

        vmin, vmax = -maximum, maximum
        cmap = "RdBu_r"

    else:

        vmin, vmax = 0, maximum
        cmap = "viridis"

    fig, axes = plt.subplots(
        2, 2,
        figsize=(13, 11),
        constrained_layout=True
    )

    for ax, method in zip(
        axes.ravel(), METHODS
    ):

        data = arrays[method]

        image = ax.pcolormesh(
            data.lon,
            data.lat,
            data.values,
            shading="auto",
            cmap=cmap,
            vmin=vmin,
            vmax=vmax
        )

        ax.set_title(method.title())
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")

        ax.set_xlim(66.5, 100)
        ax.set_ylim(6.5, 38.5)

        ax.set_aspect("equal")

    fig.colorbar(
        image,
        ax=axes.ravel().tolist(),
        label=(
            "Correlation"
            if parameter == "correlation"
            else "mm"
        ),
        shrink=0.8
    )

    fig.suptitle(
        f"Spatial {parameter.replace('_', ' ').title()}"
    )

    fig.savefig(
        PLOTS / f"06_spatial_{parameter}.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Generated spatial map:", parameter)


# =========================================
# 8. TEMPORAL COMPARISON
# =========================================

for period in ["daily", "monthly"]:

    df = pd.read_csv(
        TABLES / f"common_{period}_rainfall_2020.csv",
        parse_dates=["time"]
    )

    plt.figure(figsize=(13, 6))

    for name in all_values:

        plt.plot(
            df["time"],
            df[name],
            label=name,
            color=COLORS[name],
            linewidth=1.2
        )

    plt.ylabel("Rainfall (mm)")
    plt.title(
        f"{period.title()} Rainfall Comparison"
    )

    plt.legend()
    plt.grid(alpha=0.2)

    save(f"07_{period}_comparison")


# =========================================
# 9. MONTHLY BIAS
# =========================================

monthly = pd.read_csv(
    TABLES / "common_monthly_rainfall_2020.csv",
    parse_dates=["time"]
)

plt.figure(figsize=(11, 6))

for method in METHODS:

    plt.plot(
        monthly["time"],
        monthly[method] - monthly["IMD"],
        marker="o",
        label=method,
        color=COLORS[method]
    )

plt.axhline(0, color="black", linestyle="--")
plt.ylabel("Rainfall bias (mm)")
plt.title("Monthly Rainfall Bias")
plt.legend()
plt.grid(alpha=0.2)

save("08_monthly_bias")


# =========================================
# 10. SEASONAL COMPARISON
# =========================================

seasonal = pd.read_csv(
    TABLES / "seasonal_comparison_2020.csv"
)

seasonal = seasonal.pivot(
    index="season",
    columns="dataset",
    values="rainfall_mm"
)

seasonal = seasonal.reindex([
    "Winter_JF",
    "Pre_Monsoon_MAM",
    "Monsoon_JJAS",
    "Post_Monsoon_OND"
])

seasonal = seasonal[
    ["IMD"] + METHODS
]

seasonal.plot(
    kind="bar",
    figsize=(12, 6),
    color=[
        COLORS[n] for n in seasonal.columns
    ]
)

plt.ylabel("Seasonal rainfall (mm)")
plt.title("Seasonal Rainfall Comparison")
plt.xticks(rotation=15)

save("09_seasonal_comparison")


# =========================================
# 11. PERFORMANCE METRIC GRAPHS
# =========================================

parameters = [
    "mae_mm",
    "rmse_mm",
    "bias_mm",
    "pearson_r",
    "nse",
    "kge",
    "sd_ratio",
    "pbias_percent",
    "pod",
    "far",
    "csi"
]

for parameter in parameters:

    plt.figure(figsize=(8, 5))

    bars = plt.bar(
        metrics["method"],
        metrics[parameter],
        color=[
            COLORS[m]
            for m in metrics["method"]
        ]
    )

    plt.bar_label(
        bars,
        fmt="%.3f",
        padding=3
    )

    plt.title(
        parameter.replace("_", " ").upper()
    )

    plt.margins(y=0.15)

    save(f"10_metric_{parameter}")


# =========================================
# 12. ALGORITHM RANKING
# =========================================

ranking = pd.read_csv(
    TABLES / "algorithm_ranking_2020.csv"
)

plt.figure(figsize=(8, 5))

bars = plt.barh(
    ranking["method"],
    ranking["average_metric_rank"],
    color=[
        COLORS[m] for m in ranking["method"]
    ]
)

plt.bar_label(
    bars,
    fmt="%.3f",
    padding=3
)

plt.gca().invert_yaxis()
plt.xlim(0, 4)
plt.xlabel("Average rank (lower is better)")
plt.title("Overall Algorithm Ranking")

save("11_algorithm_ranking")

print("\nFINAL VISUALIZATION COMPLETE")

print(
    "PNG files:",
    len(list(PLOTS.glob("*.png")))
)
