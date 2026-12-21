"""Download hourly air quality (CAMS via Open-Meteo) and daily weather per city.

Open-Meteo needs no key. The air-quality endpoint serves the CAMS reanalysis,
which is modelled data, not a ground station: that caveat is carried into the
README and the report.
"""
from __future__ import annotations

import gzip
import json
import pathlib
import time
import urllib.parse
import urllib.request

import pandas as pd

AIR_QUALITY = "https://air-quality-api.open-meteo.com/v1/air-quality"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"

START = "2023-01-01"
END = "2026-11-30"
TIMEZONE = "Africa/Cairo"

AQ_VARS = ["pm2_5", "pm10", "dust", "nitrogen_dioxide", "ozone", "sulphur_dioxide"]
WEATHER_VARS = ["wind_speed_10m_mean", "precipitation_sum", "temperature_2m_mean"]

CITIES = {
    "cairo": {"name": "Cairo", "lat": 30.0444, "lon": 31.2357, "region": "Greater Cairo"},
    "alexandria": {"name": "Alexandria", "lat": 31.2001, "lon": 29.9187, "region": "Mediterranean coast"},
    "mansoura": {"name": "Mansoura", "lat": 31.0409, "lon": 31.3785, "region": "Nile Delta"},
    "asyut": {"name": "Asyut", "lat": 27.1809, "lon": 31.1837, "region": "Upper Egypt"},
    "aswan": {"name": "Aswan", "lat": 24.0889, "lon": 32.8998, "region": "Southern desert"},
}

MIN_HOURS_PER_DAY = 18


def _get(url: str, retries: int = 4) -> dict:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                return json.load(response)
        except Exception as error:  # network flakiness, retry with backoff
            last = error
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Open-Meteo request failed: {url}") from last


def fetch_hourly(lat: float, lon: float, start: str = START, end: str = END) -> pd.DataFrame:
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": ",".join(AQ_VARS),
            "start_date": start,
            "end_date": end,
            "timezone": TIMEZONE,
        }
    )
    payload = _get(f"{AIR_QUALITY}?{query}")
    frame = pd.DataFrame(payload["hourly"])
    frame["time"] = pd.to_datetime(frame["time"])
    return frame


def fetch_weather(lat: float, lon: float, start: str = START, end: str = END) -> pd.DataFrame:
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "daily": ",".join(WEATHER_VARS),
            "start_date": start,
            "end_date": end,
            "timezone": TIMEZONE,
        }
    )
    payload = _get(f"{ARCHIVE}?{query}")
    frame = pd.DataFrame(payload["daily"]).rename(columns={"time": "date"})
    frame["date"] = pd.to_datetime(frame["date"])
    return frame


def daily_aggregate(hourly: pd.DataFrame, min_hours: int = MIN_HOURS_PER_DAY) -> pd.DataFrame:
    """Collapse hourly rows to one row per calendar day.

    A day is only reported when at least `min_hours` of its hours carry data,
    so a partly covered day cannot masquerade as a clean one.
    """
    frame = hourly.copy()
    frame["date"] = frame["time"].dt.normalize()
    grouped = frame.groupby("date")
    daily = pd.DataFrame(
        {
            "pm2_5": grouped["pm2_5"].mean(),
            "pm2_5_max": grouped["pm2_5"].max(),
            "pm10": grouped["pm10"].mean(),
            "dust": grouped["dust"].mean(),
            "nitrogen_dioxide": grouped["nitrogen_dioxide"].mean(),
            "ozone": grouped["ozone"].mean(),
            "sulphur_dioxide": grouped["sulphur_dioxide"].mean(),
            "hours": grouped["pm2_5"].count(),
        }
    )
    daily.loc[daily["hours"] < min_hours, [c for c in daily.columns if c != "hours"]] = float("nan")
    return daily.reset_index()


def fetch_all(raw_dir: pathlib.Path | str = "data/raw", keep_hourly: bool = True) -> None:
    raw = pathlib.Path(raw_dir)
    raw.mkdir(parents=True, exist_ok=True)
    for slug, meta in CITIES.items():
        hourly = fetch_hourly(meta["lat"], meta["lon"])
        weather = fetch_weather(meta["lat"], meta["lon"])
        daily = daily_aggregate(hourly).merge(weather, on="date", how="left")
        daily.insert(0, "city", slug)
        daily.to_csv(raw / f"{slug}_daily.csv", index=False)
        if keep_hourly:
            with gzip.open(raw / f"{slug}_hourly.csv.gz", "wt", encoding="utf-8") as handle:
                hourly.to_csv(handle, index=False)
        covered = int(daily["pm2_5"].notna().sum())
        print(f"  {meta['name']:<12} {len(hourly):>6} hours -> {covered:>4} complete days")
