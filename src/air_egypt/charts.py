"""Charts. matplotlib only."""
from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from . import analysis  # noqa: E402

INK = "#16212b"
ACCENT = "#0f766e"
DUST = "#b45309"
MUTED = "#6b7280"
GRID = "#e5e7eb"

plt.rcParams.update(
    {
        "figure.dpi": 160,
        "font.size": 9,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "axes.titlesize": 11,
        "axes.titleweight": "600",
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _save(fig, out_dir: pathlib.Path, name: str) -> pathlib.Path:
    path = out_dir / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def calendar_heatmap(frame: pd.DataFrame, out_dir: pathlib.Path, title: str = "Cairo") -> pathlib.Path:
    matrix = analysis.calendar_matrix(frame)
    fig, ax = plt.subplots(figsize=(9.0, 2.6))
    cmap = LinearSegmentedColormap.from_list("pm", ["#f0fdfa", "#5eead4", "#f59e0b", "#b91c1c"])
    mesh = ax.imshow(matrix.values, aspect="auto", cmap=cmap, vmin=0, vmax=60)
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)
    month_starts = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
    ax.set_xticks(month_starts)
    ax.set_xticklabels(MONTHS)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    bar = fig.colorbar(mesh, ax=ax, pad=0.01, fraction=0.03)
    bar.set_label("PM2.5, µg/m³ (daily mean)", fontsize=8)
    ax.set_title(f"{title}: every day of PM2.5, {int(matrix.index.min())}–{int(matrix.index.max())}")
    return _save(fig, out_dir, "calendar-cairo.png")


def monthly_climatology(panel: pd.DataFrame, out_dir: pathlib.Path) -> pathlib.Path:
    fig, ax = plt.subplots(figsize=(6.6, 4.0))
    palette = ["#0f766e", "#0891b2", "#6366f1", "#b45309", "#9333ea"]
    for colour, (slug, frame) in zip(palette, panel.groupby("city")):
        series = analysis.monthly_mean(frame)
        ax.plot(series.index, series.values, marker="o", markersize=3.5, color=colour,
                label=frame["name"].iloc[0])
    ax.axhline(analysis.WHO_DAILY_PM25, color=MUTED, linestyle="--", linewidth=1)
    ax.text(1.05, analysis.WHO_DAILY_PM25 + 1.5, "WHO 24-hour guideline, 15", fontsize=8, color=MUTED)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("PM2.5, µg/m³")
    ax.set_title("The year has two pollution seasons, and they are not the same")
    ax.legend(frameon=False, ncol=2, fontsize=8)
    return _save(fig, out_dir, "monthly-climatology.png")


def cairo_seasonality(frame: pd.DataFrame, out_dir: pathlib.Path) -> pathlib.Path:
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.0), sharex=True)
    specs = [
        ("pm2_5", "PM2.5", ACCENT),
        ("dust", "Saharan dust", DUST),
        ("nitrogen_dioxide", "NO₂", "#6366f1"),
    ]
    for ax, (column, label, colour) in zip(axes, specs):
        series = analysis.monthly_mean(frame, column)
        ax.plot(series.index, series.values, marker="o", markersize=3, color=colour)
        ax.set_title(label, fontsize=10)
        ax.set_xticks([1, 4, 7, 10])
        ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
    axes[0].set_ylabel("µg/m³, monthly mean")
    fig.suptitle("Cairo: dust peaks in spring, combustion peaks in winter", fontsize=11, y=1.04)
    return _save(fig, out_dir, "cairo-seasonality.png")


def exceedance_bars(cities: pd.DataFrame, out_dir: pathlib.Path) -> pathlib.Path:
    frame = cities.sort_values("share_above_15")
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    colours = [ACCENT if slug == "cairo" else "#94a3b8" for slug in frame["city"]]
    ax.barh(frame["name"], frame["share_above_15"], color=colours, height=0.68)
    for y, value in enumerate(frame["share_above_15"]):
        ax.text(value + 1, y, f"{value:.0f}%", va="center", fontsize=8, color=MUTED)
    ax.set_xlabel("Share of days above the WHO 24-hour PM2.5 guideline")
    ax.set_title("Almost every day is above the guideline, in every city")
    ax.set_xlim(0, 105)
    ax.grid(axis="y", visible=False)
    return _save(fig, out_dir, "exceedance.png")


def wind_curve(frame: pd.DataFrame, out_dir: pathlib.Path) -> pathlib.Path:
    binned = analysis.wind_bins(frame)
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    ax.plot(binned["wind"], binned["pm2_5"], marker="o", color=ACCENT)
    for _, row in binned.iterrows():
        ax.annotate(f"{int(row['days'])}d", (row["wind"], row["pm2_5"]), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=7, color=MUTED)
    ax.set_xlabel("Daily mean wind speed, km/h (bins of equal day count)")
    ax.set_ylabel("PM2.5, µg/m³")
    ax.set_title("Calm days trap pollution; the windiest days carry dust")
    return _save(fig, out_dir, "wind.png")
