"""Pure analysis functions. No network, no plotting, no file I/O."""
from __future__ import annotations

import numpy as np
import pandas as pd

# WHO 2021 global air quality guidelines: 5 ug/m3 annual, 15 ug/m3 24-hour, PM2.5
WHO_ANNUAL_PM25 = 5.0
WHO_DAILY_PM25 = 15.0
DUST_DAY_THRESHOLD = 50.0


def days_above(series: pd.Series, threshold: float = WHO_DAILY_PM25) -> int:
    """Number of days whose daily mean exceeds the threshold."""
    values = pd.Series(series).dropna()
    return int((values > threshold).sum())


def share_days_above(series: pd.Series, threshold: float = WHO_DAILY_PM25) -> float:
    """Share of observed days above the threshold, as 0-100."""
    values = pd.Series(series).dropna()
    if values.empty:
        return float("nan")
    return float((values > threshold).mean() * 100.0)


def monthly_mean(frame: pd.DataFrame, column: str = "pm2_5") -> pd.Series:
    """Mean of `column` by calendar month (1-12)."""
    grouped = frame.dropna(subset=[column]).groupby("month")[column].mean()
    return grouped.reindex(range(1, 13))


def annual_mean(frame: pd.DataFrame, column: str = "pm2_5") -> pd.Series:
    return frame.dropna(subset=[column]).groupby("year")[column].mean()


def dust_days(frame: pd.DataFrame, threshold: float = DUST_DAY_THRESHOLD) -> int:
    """Days where the modelled Saharan dust concentration reaches the threshold."""
    return int((frame["dust"].dropna() >= threshold).sum())


def dust_share(frame: pd.DataFrame, threshold: float = DUST_DAY_THRESHOLD) -> float:
    values = frame["dust"].dropna()
    if values.empty:
        return float("nan")
    return float((values >= threshold).mean() * 100.0)


def pearson(x: pd.Series, y: pd.Series) -> float:
    """Pearson correlation over rows where both values exist."""
    frame = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(frame) < 3:
        return float("nan")
    return float(np.corrcoef(frame["x"], frame["y"])[0, 1])


def calendar_matrix(frame: pd.DataFrame, column: str = "pm2_5") -> pd.DataFrame:
    """Rows = year, columns = day of year (1-366), values = the daily mean."""
    usable = frame.dropna(subset=[column]).copy()
    usable["doy"] = usable["date"].dt.dayofyear
    usable["year"] = usable["date"].dt.year
    matrix = usable.pivot_table(index="year", columns="doy", values=column, aggfunc="mean")
    return matrix.reindex(columns=range(1, 367))


def wind_bins(frame: pd.DataFrame, column: str = "pm2_5", bins: int = 6) -> pd.DataFrame:
    """Mean pollution by wind-speed bin, plus the count in each bin."""
    usable = frame.dropna(subset=[column, "wind_speed_10m_mean"]).copy()
    usable["bin"] = pd.qcut(usable["wind_speed_10m_mean"], bins, duplicates="drop")
    grouped = usable.groupby("bin", observed=True)
    out = pd.DataFrame({"wind": grouped["wind_speed_10m_mean"].mean(), column: grouped[column].mean(),
                        "days": grouped[column].count()})
    return out.reset_index(drop=True)


def city_summary(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for slug, frame in panel.groupby("city"):
        monthly = monthly_mean(frame)
        rows.append(
            {
                "city": slug,
                "name": frame["name"].iloc[0],
                "region": frame["region"].iloc[0],
                "days": int(frame["pm2_5"].notna().sum()),
                "mean_pm2_5": float(frame["pm2_5"].mean()),
                "median_pm2_5": float(frame["pm2_5"].median()),
                "max_pm2_5": float(frame["pm2_5_max"].max()),
                "share_above_15": share_days_above(frame["pm2_5"]),
                "dust_share": dust_share(frame),
                "worst_month": int(monthly.idxmax()),
                "best_month": int(monthly.idxmin()),
                "mean_no2": float(frame["nitrogen_dioxide"].mean()),
                "wind_corr": pearson(frame["pm2_5"], frame["wind_speed_10m_mean"]),
            }
        )
    return pd.DataFrame(rows).sort_values("mean_pm2_5", ascending=False).reset_index(drop=True)


def summarise(panel: pd.DataFrame) -> dict:
    cities = city_summary(panel)
    cairo = panel[panel["city"] == "cairo"]
    spring = cairo[cairo["month"].isin([3, 4, 5])]
    autumn = cairo[cairo["month"].isin([9, 10, 11])]
    winter = cairo[cairo["month"].isin([12, 1, 2])]
    summer = cairo[cairo["month"].isin([6, 7, 8])]
    return {
        "cities": cities,
        "days": int(panel["pm2_5"].notna().sum()),
        "start": str(panel["date"].min().date()),
        "end": str(panel["date"].max().date()),
        "cairo": cities[cities["city"] == "cairo"].iloc[0].to_dict(),
        "national_mean": float(panel["pm2_5"].mean()),
        "cairo_spring": float(spring["pm2_5"].mean()),
        "cairo_summer": float(summer["pm2_5"].mean()),
        "cairo_autumn": float(autumn["pm2_5"].mean()),
        "cairo_winter": float(winter["pm2_5"].mean()),
        "cairo_spring_dust": float(spring["dust"].mean()),
        "cairo_autumn_dust": float(autumn["dust"].mean()),
        "cairo_autumn_no2": float(autumn["nitrogen_dioxide"].mean()),
        "cairo_summer_no2": float(summer["nitrogen_dioxide"].mean()),
        "cairo_wind_corr": pearson(cairo["pm2_5"], cairo["wind_speed_10m_mean"]),
        "cairo_rain_corr": pearson(cairo["pm2_5"], cairo["precipitation_sum"]),
        "cairo_worst_day": cairo.loc[cairo["pm2_5"].idxmax(), ["date", "pm2_5", "dust"]].to_dict(),
        "cairo_no2_winter": float(winter["nitrogen_dioxide"].mean()),
        "cairo_no2_summer": float(summer["nitrogen_dioxide"].mean()),
        "cairo_dust_spring": float(spring["dust"].mean()),
        "cairo_dust_summer": float(summer["dust"].mean()),
        "cairo_dust_autumn": float(autumn["dust"].mean()),
        "cairo_annual": {int(k): float(v) for k, v in annual_mean(cairo).round(1).items()},
        "worst_city": str(cities.iloc[0]["name"]),
        "worst_city_mean": float(cities.iloc[0]["mean_pm2_5"]),
        "cleanest_city": str(cities.iloc[-1]["name"]),
        "cleanest_city_mean": float(cities.iloc[-1]["mean_pm2_5"]),
        "dust_belt": cities.nlargest(2, "dust_share")[["name", "dust_share"]].values.tolist(),
    }
