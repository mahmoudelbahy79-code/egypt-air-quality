# Two seasons of Egyptian air

I wanted to know when Egypt's air is worst and why, so I pulled four years of hourly air quality data
for five cities, from Cairo to Aswan, and looked at the shape of the year.

Live page: https://mahmoudelbahy79-code.github.io/egypt-air-quality/

[![CI](https://github.com/mahmoudelbahy79-code/egypt-air-quality/actions/workflows/ci.yml/badge.svg)](https://github.com/mahmoudelbahy79-code/egypt-air-quality/actions/workflows/ci.yml)

![Every day of Cairo's PM2.5](docs/assets/calendar-cairo.png)

## What I found

- The year has two mechanisms that take turns. Winter is combustion and inversion: in Cairo, NO2
  averages 41 ug/m3 in December to February against 22 in June to August, and PM2.5 averages 30
  against 21.
- Spring is dust. Modelled Saharan dust averages 25 ug/m3 in March to May against 7 in summer, and it
  produces the extreme days. The worst day in the record, 12 September 2023, reached 92 ug/m3 as a
  daily mean with 323 ug/m3 of dust, about six times the WHO 24-hour guideline.
- It is not one country's air. Asyut averages 61 ug/m3 and Alexandria 16, a factor of 3.8. In Asyut and
  Aswan about 95% of days pass the dust threshold, against 9% in Cairo and 4% on the coast.
- 95% of Cairo days exceed the WHO 24-hour PM2.5 guideline of 15 ug/m3, and even Alexandria, the
  cleanest city, exceeds it on 41% of days. No city comes near the WHO annual guideline of 5 ug/m3.
- Wind is a U, not a line. Cairo's calmest days average 29 ug/m3, mid-range winds 22, and the windiest
  days 25, because the wind that clears the streets also lifts desert dust. The plain correlation with
  wind speed is only -0.13, which is what a U-shape does to a linear statistic.

![Monthly climatology by city](docs/assets/monthly-climatology.png)

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

make data      # download the hourly series and rebuild data/daily.csv, about 20 seconds
make report    # rebuild docs/index.html and the charts
make test      # pytest
```

## Data

Air quality comes from the CAMS reanalysis through the Open-Meteo air-quality API, hourly PM2.5, PM10,
dust, NO2, O3 and SO2, from 1 January 2023 to 30 November 2026, in Africa/Cairo time. Weather comes
from the Open-Meteo archive API: daily mean wind speed, precipitation and temperature. Both are free
and need no key. The cities are Cairo, Alexandria, Mansoura, Asyut and Aswan, with coordinates in
`src/air_egypt/fetch.py`.

## Limitations

- This is modelled data, not measured data. CAMS is a chemical transport model on a grid of roughly
  11 km. It reproduces the shape of the year well but it is not a monitor on a specific street.
  Egypt's ground monitoring network is thin, which is exactly why a consistent four-year series has to
  come from a model.
- The modelled dust field runs very high over Upper Egypt, where a grid cell includes desert surface,
  and it can exceed PM10 in the same cell. I use dust as an indicator of episodes and seasonality, not
  as a street-level concentration.
- A day enters the panel only when at least 18 of its 24 hours carry data. Otherwise it is missing
  rather than filled.
- Thresholds are the WHO 2021 guidelines, 15 ug/m3 for a 24-hour mean and 5 ug/m3 annual. A dust day
  means a modelled dust concentration of at least 50 ug/m3, a convention I chose and am stating so it
  can be argued with.
- Nothing here is a source apportionment, a health estimate or a causal claim about a policy. NO2 marks
  traffic and combustion, it is not a measure of smoke.

CI rebuilds the panel and the page from the committed snapshot on every push and fails if the data
changes, so the published numbers cannot drift from the code that produced them.

## Licence

Code and text: MIT. Data: CAMS and Open-Meteo, CC BY 4.0.
