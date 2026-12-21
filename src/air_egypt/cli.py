"""Command line entry point: python -m air_egypt [fetch|build|report|all]."""
from __future__ import annotations

import argparse
import pathlib

import pandas as pd

from . import analysis, build, charts, fetch, report

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PANEL = ROOT / "data" / "daily.csv"
DOCS = ROOT / "docs"


def cmd_fetch(_: argparse.Namespace) -> None:
    print("Fetching CAMS air quality and weather")
    fetch.fetch_all(RAW)


def cmd_build(_: argparse.Namespace) -> None:
    frame = build.build_panel(RAW)
    build.write_panel(frame, PANEL)
    print(f"Panel written to {PANEL} ({len(frame)} city-days)")


def cmd_report(_: argparse.Namespace) -> None:
    frame = pd.read_csv(PANEL, parse_dates=["date"])
    summary = analysis.summarise(frame)
    assets = DOCS / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    cairo = frame[frame["city"] == "cairo"]
    charts.calendar_heatmap(cairo, assets)
    charts.monthly_climatology(frame, assets)
    charts.cairo_seasonality(cairo, assets)
    charts.exceedance_bars(summary["cities"], assets)
    charts.wind_curve(cairo, assets)
    path = report.build_report(frame, summary, DOCS)
    print(f"Report written to {path}")
    print(f"  cairo mean={summary['cairo']['mean_pm2_5']:.1f} above15={summary['cairo']['share_above_15']:.0f}%")


def cmd_all(args: argparse.Namespace) -> None:
    cmd_fetch(args)
    cmd_build(args)
    cmd_report(args)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="air_egypt", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, function in (("fetch", cmd_fetch), ("build", cmd_build), ("report", cmd_report), ("all", cmd_all)):
        sub.add_parser(name).set_defaults(func=function)
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
