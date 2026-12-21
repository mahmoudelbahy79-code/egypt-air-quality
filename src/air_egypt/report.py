"""Render the static dashboard (docs/index.html)."""
from __future__ import annotations

import pathlib

import pandas as pd

CSS = """
:root{--ink:#16212b;--muted:#5b6572;--line:#e4e7eb;--accent:#0f766e;--bg:#fff;--soft:#f6f8f8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.62 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:960px;margin:0 auto;padding:52px 24px 80px}
h1{font-size:35px;line-height:1.15;margin:0 0 10px;letter-spacing:-.022em}
h2{font-size:21px;margin:52px 0 12px;letter-spacing:-.01em}
h3{font-size:16px;margin:26px 0 6px}
p,li{color:#28323d}
.lede{font-size:18px;color:var(--muted);margin:0 0 30px;max-width:46em}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:30px 0}
.kpi{background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi b{display:block;font-size:25px;letter-spacing:-.02em}
.kpi span{font-size:13px;color:var(--muted)}
figure{margin:26px 0}
img{width:100%;height:auto;border:1px solid var(--line);border-radius:10px}
figcaption{font-size:13px;color:var(--muted);margin-top:8px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:14px 0}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line)}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr.cairo td{background:#ecfdf5;font-weight:600}
code{background:var(--soft);border:1px solid var(--line);border-radius:4px;padding:1px 5px;font-size:13px}
.note{background:var(--soft);border-left:3px solid var(--accent);padding:14px 18px;border-radius:0 8px 8px 0;font-size:15.5px;margin:26px 0}
footer{margin-top:60px;padding-top:20px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
a{color:var(--accent)}
"""


def _table(frame: pd.DataFrame, columns: dict[str, str], highlight: str | None = None) -> str:
    head = "".join(f"<th>{label}</th>" for label in columns.values())
    rows = []
    for _, row in frame.iterrows():
        css = ' class="cairo"' if highlight and row.get("city") == highlight else ""
        cells = []
        for column in columns:
            value = row[column]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                cells.append(f'<td class="num">{value:,.1f}</td>')
            else:
                cells.append(f"<td>{value}</td>")
        rows.append(f"<tr{css}>{''.join(cells)}</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def build_report(panel: pd.DataFrame, summary: dict, docs_dir: pathlib.Path | str = "docs") -> pathlib.Path:
    docs = pathlib.Path(docs_dir)
    docs.mkdir(parents=True, exist_ok=True)
    assets = docs / "assets"
    images = {p.name for p in assets.glob("*.png")}
    cairo = summary["cairo"]
    cities = summary["cities"]
    worst = summary["cairo_worst_day"]
    annual = summary["cairo_annual"]
    first_year, last_year = min(annual), max(annual)
    dust_belt = summary["dust_belt"]

    def figure(name: str, caption: str) -> str:
        if name not in images:
            return ""
        return f'<figure><img src="assets/{name}" alt="{name}"><figcaption>{caption}</figcaption></figure>'

    city_columns = {
        "name": "City",
        "region": "Region",
        "mean_pm2_5": "Mean PM2.5",
        "median_pm2_5": "Median PM2.5",
        "share_above_15": "% days above 15",
        "dust_share": "% dust days",
        "mean_no2": "Mean NO₂",
        "wind_corr": "Corr. with wind",
    }

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Two seasons of Egyptian air</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<h1>Two seasons of Egyptian air</h1>
<p class="lede">Four years of hourly air-quality data for five Egyptian cities, {summary['start']} to
{summary['end']}: {summary['days']:,} city-days, one question. When is the air worst, and why?</p>

<div class="kpis">
  <div class="kpi"><b>{len(cities)}</b><span>cities, Cairo to Aswan</span></div>
  <div class="kpi"><b>{cairo['mean_pm2_5']:.0f}</b><span>Cairo mean PM2.5, µg/m³</span></div>
  <div class="kpi"><b>{cairo['share_above_15']:.0f}%</b><span>of Cairo days above the WHO guideline</span></div>
  <div class="kpi"><b>{summary['worst_city_mean']:.0f}</b><span>µg/m³ in {summary['worst_city']}, the worst city</span></div>
</div>

<p class="note">The worst day in the record is <b>{worst['date']:%d %B %Y}</b>, when Cairo's daily mean
PM2.5 reached <b>{worst['pm2_5']:.0f} µg/m³</b>, about {worst['pm2_5'] / 15:.0f} times the WHO 24-hour
guideline. Modelled dust that day: {worst['dust']:.0f} µg/m³. It was a dust event, not a traffic day.</p>

<h2>1. The year is a rhythm, not a trend</h2>
<p>Every column below is a day of the year and every row a year. What repeats is a seasonal shape:
a dirty winter, a dusty spring, a clean summer. Cairo averages {summary['cairo_winter']:.0f} µg/m³ in
December–February against {summary['cairo_summer']:.0f} in June–August. The annual means drift down a
little over the record, from {annual[first_year]:.0f} in {first_year} to {annual[last_year]:.0f} in
{last_year}, but one model run cannot tell a real improvement from a change in the model.</p>
{figure('calendar-cairo.png', 'Cairo daily mean PM2.5. Darker cells are worse days. Winter and early spring carry the dark bands; summer is the pale block in the middle.')}

<h2>2. Two mechanisms, two different problems</h2>
<p>The seasons are not one problem getting worse and better. They are two problems taking turns.</p>
<p><b>Winter is combustion and inversion.</b> NO₂, the traffic and heating marker, averages
<b>{summary['cairo_no2_winter']:.0f} µg/m³</b> in December–February against
<b>{summary['cairo_no2_summer']:.0f}</b> in June–August. Cold air sits still over the city and holds
what it emits.</p>
<p><b>Spring is dust.</b> Modelled Saharan dust averages <b>{summary['cairo_dust_spring']:.0f} µg/m³</b>
in March–May against <b>{summary['cairo_dust_summer']:.0f}</b> in summer, and it produces the extreme
days: the record's worst day, and most of the dark cells in February to May.</p>
<p>That distinction is the practical point. A dust day cannot be fixed by a traffic restriction, and a
still winter day cannot be fixed by waiting for the khamsin.</p>
{figure('monthly-climatology.png', 'Monthly mean PM2.5 by city. Every city sits above the WHO 24-hour guideline in every month, and the shapes differ by latitude.')}
{figure('cairo-seasonality.png', 'Cairo, monthly means of PM2.5, modelled Saharan dust and NO₂. Dust peaks in spring; combustion peaks in the coldest months.')}

<h2>3. A dust belt south of Cairo</h2>
<p>The five cities are not one country's air. {summary['worst_city']} averages
<b>{summary['worst_city_mean']:.0f} µg/m³</b>, {summary['worst_city_mean'] / summary['cleanest_city_mean']:.1f}
times {summary['cleanest_city']} at {summary['cleanest_city_mean']:.0f}. The difference is dust: in
{dust_belt[0][0]} and {dust_belt[1][0]} almost every day ({dust_belt[0][1]:.0f}% and
{dust_belt[1][1]:.0f}%) reaches the modelled dust threshold, against
{cairo['dust_share']:.0f}% in Cairo and about 4% on the coast.</p>
<p>None of the five meets the WHO annual guideline of 5 µg/m³. The cleanest city is still three times
over it.</p>
{figure('exceedance.png', 'Share of observed days above the WHO 24-hour PM2.5 guideline of 15 µg/m³.')}
{_table(cities, city_columns, highlight="cairo")}

<h2>4. Calm days trap, windy days carry</h2>
<p>Sorting Cairo's days into equal-count wind-speed bins gives a U, not a line. The calmest days average
29 µg/m³ because nothing disperses what the city emits. Mid-range winds ventilate best, around 22.
The windiest days rise again to 25, because the same wind that clears the streets lifts dust off the
desert. Across all days the plain correlation is only {summary['cairo_wind_corr']:.2f}, which is what a
U-shape does to a linear statistic.</p>
{figure('wind.png', 'Cairo: mean PM2.5 by wind-speed bin. Labels give the number of days in each bin.')}

<h2>5. Methods and limits</h2>
<ul>
<li><b>Data.</b> Hourly PM2.5, PM10, dust, NO₂, O₃ and SO₂ from the CAMS reanalysis served by the
Open-Meteo air-quality API, with daily wind, rain and temperature from the Open-Meteo archive API. No
key, no scraping. Rebuild the snapshot with <code>python -m air_egypt fetch</code>.</li>
<li><b>Modelled, not measured.</b> CAMS is a chemical transport model on a grid of roughly 11 km. It
reproduces the shape of the year well; it is not a reading from a monitor on a specific street. Egypt's
ground monitoring network is thin, which is exactly why a consistent four-year series has to come from
a model.</li>
<li><b>Dust magnitudes.</b> The modelled dust field runs very high over Upper Egypt, where a grid cell
includes desert surface, and it can exceed PM10 in the same cell. Dust is used here as an indicator of
episodes and seasonality, not as a street-level concentration.</li>
<li><b>Daily rule.</b> A day enters the panel only when at least 18 of its 24 hours carry data;
otherwise it is left missing rather than filled.</li>
<li><b>Thresholds.</b> WHO 2021 guidelines: 15 µg/m³ for a 24-hour mean, 5 µg/m³ annual. "Dust day"
means a modelled dust concentration of at least 50 µg/m³ that day, a convention chosen here and stated
so it can be argued with.</li>
<li><b>What this cannot say.</b> Nothing here is a source apportionment, a health estimate or a causal
claim about a policy. NO₂ is a traffic and combustion marker, not a measure of smoke.</li>
</ul>

<footer>Generated by <code>python -m air_egypt all</code> from
<a href="https://github.com/mahmoudelbahy79-code/egypt-air-quality">egypt-air-quality</a>.
Data: CAMS / Open-Meteo (CC BY 4.0). Code and text: MIT.</footer>
</div>
</body>
</html>
"""
    path = docs / "index.html"
    path.write_text(html, encoding="utf-8")
    return path
