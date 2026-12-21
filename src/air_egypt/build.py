"""Combine the per-city daily snapshots into one tidy panel."""
from __future__ import annotations

import pathlib

import pandas as pd

from .fetch import CITIES

COLUMNS = [
    "city",
    "name",
    "region",
    "date",
    "pm2_5",
    "pm2_5_max",
    "pm10",
    "dust",
    "nitrogen_dioxide",
    "ozone",
    "sulphur_dioxide",
    "wind_speed_10m_mean",
    "precipitation_sum",
    "temperature_2m_mean",
]


def build_panel(raw_dir: pathlib.Path | str = "data/raw") -> pd.DataFrame:
    raw = pathlib.Path(raw_dir)
    frames = []
    for slug, meta in CITIES.items():
        path = raw / f"{slug}_daily.csv"
        if not path.exists():
            raise FileNotFoundError(f"missing snapshot for {slug}: run fetch first")
        frame = pd.read_csv(path, parse_dates=["date"])
        frame.insert(1, "name", meta["name"])
        frame.insert(2, "region", meta["region"])
        frames.append(frame)
    panel = pd.concat(frames, ignore_index=True)
    panel["month"] = panel["date"].dt.month
    panel["year"] = panel["date"].dt.year
    return panel[COLUMNS + ["month", "year"]].sort_values(["city", "date"])


def write_panel(panel: pd.DataFrame, out_path: pathlib.Path | str = "data/daily.csv") -> None:
    out = pathlib.Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    panel.round(3).to_csv(out, index=False)
