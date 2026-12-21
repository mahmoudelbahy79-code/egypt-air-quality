"""Unit tests for the analysis layer. No network."""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd
import pytest

from air_egypt import analysis, build, fetch


def make_daily(days: int = 60, city: str = "cairo") -> pd.DataFrame:
    dates = pd.date_range("2024-01-01", periods=days, freq="D")
    rng = np.random.default_rng(3)
    pm = 20 + 15 * np.sin(np.linspace(0, 6, days)) + rng.normal(0, 2, days)
    return pd.DataFrame(
        {
            "city": city,
            "name": city.title(),
            "region": "Test",
            "date": dates,
            "pm2_5": pm,
            "pm2_5_max": pm * 1.5,
            "pm10": pm * 1.6,
            "dust": np.where(np.arange(days) % 10 == 0, 60.0, 10.0),
            "nitrogen_dioxide": 30 + rng.normal(0, 3, days),
            "ozone": 60 + rng.normal(0, 5, days),
            "sulphur_dioxide": 8 + rng.normal(0, 1, days),
            "wind_speed_10m_mean": 10 + rng.normal(0, 2, days),
            "precipitation_sum": 0.0,
            "temperature_2m_mean": 22 + rng.normal(0, 2, days),
        }
    ).assign(
        month=lambda f: f["date"].dt.month,
        year=lambda f: f["date"].dt.year,
    )


def test_daily_aggregate_requires_most_of_the_day():
    hours = pd.date_range("2024-03-01 00:00", periods=30, freq="h")
    frame = pd.DataFrame(
        {
            "time": hours,
            "pm2_5": [10.0] * 30,
            "pm10": [20.0] * 30,
            "dust": [5.0] * 30,
            "nitrogen_dioxide": [30.0] * 30,
            "ozone": [50.0] * 30,
            "sulphur_dioxide": [3.0] * 30,
        }
    )
    daily = fetch.daily_aggregate(frame)
    full = daily.iloc[0]
    partial = daily.iloc[1]
    assert full["hours"] == 24
    assert full["pm2_5"] == pytest.approx(10.0)
    assert partial["hours"] == 6
    assert np.isnan(partial["pm2_5"])


def test_share_days_above_counts_only_observed_days():
    series = pd.Series([10.0, 20.0, np.nan, 30.0, 5.0])
    assert analysis.days_above(series) == 2
    assert analysis.share_days_above(series) == pytest.approx(50.0)
    assert np.isnan(analysis.share_days_above(pd.Series([np.nan, np.nan])))


def test_monthly_mean_returns_twelve_months():
    frame = make_daily(90)
    series = analysis.monthly_mean(frame)
    assert len(series) == 12
    assert series.index.tolist() == list(range(1, 13))
    assert not series.dropna().empty


def test_dust_days_use_the_stated_threshold():
    frame = make_daily(30)
    assert analysis.dust_days(frame) == 3
    assert analysis.dust_share(frame) == pytest.approx(10.0)


def test_pearson_matches_numpy_and_ignores_missing():
    frame = make_daily(40)
    expected = np.corrcoef(frame["pm2_5"], frame["wind_speed_10m_mean"])[0, 1]
    assert analysis.pearson(frame["pm2_5"], frame["wind_speed_10m_mean"]) == pytest.approx(expected)
    assert np.isnan(analysis.pearson(pd.Series([1.0, 2.0]), pd.Series([1.0, np.nan])))


def test_calendar_matrix_shape_and_no_invention():
    frame = make_daily(365)
    matrix = analysis.calendar_matrix(frame)
    assert list(matrix.columns) == list(range(1, 367))
    assert matrix.loc[2024, 1:365].notna().all()
    assert matrix[366].isna().all()


def test_wind_bins_are_ordered_and_cover_every_day():
    frame = make_daily(120)
    binned = analysis.wind_bins(frame)
    assert binned["wind"].is_monotonic_increasing
    assert binned["days"].sum() == len(frame)


def test_city_summary_is_ranked_by_pollution():
    panel = pd.concat([make_daily(60, "cairo"), make_daily(60, "aswan").assign(pm2_5=lambda f: f["pm2_5"] / 2)])
    summary = analysis.city_summary(panel)
    assert summary.iloc[0]["city"] == "cairo"
    assert set(summary["city"]) == {"cairo", "aswan"}


def test_build_panel_merges_every_city(tmp_path: pathlib.Path):
    raw = tmp_path / "raw"
    raw.mkdir()
    for slug in fetch.CITIES:
        frame = make_daily(10, slug).drop(columns=["name", "region", "month", "year"])
        frame.to_csv(raw / f"{slug}_daily.csv", index=False)
    panel = build.build_panel(raw)
    assert set(panel["city"]) == set(fetch.CITIES)
    assert len(panel) == 10 * len(fetch.CITIES)
    assert panel["pm2_5"].notna().all()


def test_committed_panel_is_sane():
    path = pathlib.Path(__file__).resolve().parents[1] / "data" / "daily.csv"
    if not path.exists():
        pytest.skip("panel not built yet")
    frame = pd.read_csv(path)
    assert not frame.duplicated(subset=["city", "date"]).any()
    values = frame["pm2_5"].dropna()
    assert (values >= 0).all()
    assert values.between(0, 1000).all()
